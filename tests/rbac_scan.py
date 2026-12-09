"""Static scan of every API route: who may call it. Owner: Tamim (Week 7).
It READS the source code (no Flask, no database), so a new route that forgets its login check is caught the moment tests run.
Regenerate the document after adding a route:   python tests/rbac_scan.py --write"""
import ast, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
METHODS = {"get", "post", "put", "patch", "delete"}
COMPOSITE = {  # guards that bundle several checks (defined in the route files)
    "provider_guard": ["require_auth", "require_contact_verified", "require_verified_identity", "approved_provider"],
    "student_guard": ["require_auth", "require_category(student)", "require_contact_verified", "require_verified_identity"],
}
PUBLIC_ALLOWED = {("POST", "/api/auth/register"), ("POST", "/api/auth/verify-email"), ("POST", "/api/auth/login"), ("GET", "/api/payments/bkash/callback")}
# Rules the code checks INSIDE the route (the owner of a record). Kept here so the document explains them.
OBJECT_RULES = {
    ("GET", "/api/bookings/<uuid:booking_id>"): "Only the student or the provider of that booking (403 for anyone else).",
    ("GET", "/api/bookings/mine"): "Only bookings where I am the student or the provider.",
    ("PATCH", "/api/bookings/<uuid:booking_id>/cancel"): "Only the student or the provider of that booking.",
    ("PATCH", "/api/offers/<uuid:offer_id>/cancel"): "Only the owner of the offer.",
    ("GET", "/api/offers/mine"): "Only my own offers.",
    ("GET", "/api/verification/documents/<uuid:doc_id>/file"): "Owner, the assigned officer, or an admin. Every view is audited.",
    ("POST", "/api/verification/documents/<uuid:doc_id>/review"): "Only the officer it is assigned to (or an admin). Never your own documents.",
    ("POST", "/api/verification/documents/<uuid:doc_id>/claim"): "Never your own documents.",
    ("GET", "/api/trips/<uuid:trip_id>"): "Only the two people of the booking (404 for anyone else).",
    ("GET", "/api/trips/mine"): "Only my own trips.",
    ("POST", "/api/trips/<uuid:trip_id>/location"): "Only the two people of the booking, only while the trip is in progress.",
    ("POST", "/api/trips/<uuid:trip_id>/end"): "Only the two people of the booking.",
    ("GET", "/api/payments/status"): "Only the student who owns the booking.",
    ("GET", "/api/payments/mine"): "Only my own payments.",
    ("GET", "/api/payments/bkash/callback"): "No login: bKash sends the browser here. The server asks bKash itself before trusting anything.",
    ("GET", "/api/notifications"): "Only my own notifications.",
    ("POST", "/api/notifications/read"): "Only my own notifications.",
    ("GET", "/api/complaints/mine"): "Only my own complaints.",
    ("GET", "/api/no-shows/mine"): "Only reports I made or that are about me.",
    ("POST", "/api/no-shows/<uuid:no_show_id>/respond"): "Only the person who was reported.",
    ("POST", "/api/no-shows/<uuid:no_show_id>/appeal"): "Only the person who was reported, once, within 7 days.",
    ("POST", "/api/admin/no-shows/<uuid:no_show_id>/decide"): "Never an officer who is part of the report.",
    ("GET", "/api/admin/no-shows/<uuid:no_show_id>/evidence"): "Every view is audited.",
    ("POST", "/api/admin/users/<uuid:user_id>/role"): "Not your own account.",
    ("POST", "/api/admin/users/<uuid:user_id>/suspend"): "Not your own account.",
}

def _prefixes():
    tree = ast.parse((ROOT / "app" / "__init__.py").read_text())
    imports = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("routes."):
            for a in n.names:
                imports[a.asname or a.name] = (n.module.split(".")[1], a.name)
    out = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "register_blueprint":
            prefix = next(k.value.value for k in n.keywords if k.arg == "url_prefix")
            out[imports[n.args[0].id]] = prefix
    return out

def _constants(tree):
    """Module-level tuples such as ADMIN = ("admin",), so that require_staff(*ADMIN) can be read."""
    out = {}
    consts = lambda v: isinstance(v, ast.Tuple) and all(isinstance(e, ast.Constant) for e in v.elts)
    for n in tree.body:
        if not isinstance(n, ast.Assign):
            continue
        for t in n.targets:
            if isinstance(t, ast.Name) and consts(n.value):                         # ADMIN = ("admin",)
                out[t.id] = [e.value for e in n.value.elts]
            elif isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) and len(t.elts) == len(n.value.elts):   # A, B = ("a",), ("b",)
                for name, val in zip(t.elts, n.value.elts):
                    if isinstance(name, ast.Name) and consts(val):
                        out[name.id] = [e.value for e in val.elts]
    return out

def _guard_name(dec, consts):
    call = dec if isinstance(dec, ast.Call) else None
    target = call.func if call else dec
    name = target.id if isinstance(target, ast.Name) else target.attr if isinstance(target, ast.Attribute) else None
    args = []
    for a in (call.args if call else []):
        if isinstance(a, ast.Constant):
            args.append(a.value)
        elif isinstance(a, ast.Starred) and isinstance(a.value, ast.Name):
            args += consts.get(a.value.id, [f"?{a.value.id}"])        # a name we cannot resolve shows up as ?NAME and fails the tests
    return name, args

def scan():
    rows = []
    for (module, bp_name), prefix in _prefixes().items():
        tree = ast.parse((ROOT / "app" / "routes" / f"{module}.py").read_text())
        consts = _constants(tree)
        for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
            route, guards = None, []
            for dec in fn.decorator_list:
                call = dec if isinstance(dec, ast.Call) else None
                tgt = call.func if call else dec
                if isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == bp_name and tgt.attr in METHODS:
                    route = (tgt.attr.upper(), call.args[0].value if call and call.args else "")
                    continue
                name, args = _guard_name(dec, consts)
                if name == "limit":                       # rate limiter, not an access rule
                    continue
                if name in COMPOSITE:
                    guards += COMPOSITE[name]
                elif name == "require_category":
                    guards.append(f"require_category({','.join(args)})")
                elif name == "require_staff":
                    guards.append(f"require_staff({','.join(args)})")
                else:
                    guards.append(name)
            if route:
                audited = any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "audit" for c in ast.walk(fn))
                rows.append({"method": route[0], "path": prefix + route[1], "function": fn.name, "module": module, "guards": guards, "audited": audited})
    return sorted(rows, key=lambda r: (r["path"], r["method"]))

def staff_roles(row):
    for g in row["guards"]:
        if g.startswith("require_staff("):
            return tuple(x for x in g[len("require_staff("):-1].split(",") if x)
    return ()

def has(row, name):
    return any(g == name or g.startswith(name + "(") for g in row["guards"])

def who(row):
    if "require_auth" not in row["guards"]:
        return "Anyone (public)"
    parts = ["Logged in"]
    if has(row, "require_contact_verified"): parts.append("email and phone verified")
    if has(row, "require_verified_identity"): parts.append("identity verified")
    if has(row, "approved_provider"): parts.append("approved rider")
    cat = next((g for g in row["guards"] if g.startswith("require_category(")), None)
    if cat: parts.append(cat[len("require_category("):-1].replace(",", " or ") + " accounts only")
    roles = staff_roles(row)
    if roles: parts.append("staff: " + ", ".join(roles))
    return " + ".join(parts)

def markdown():
    rows = scan()
    out = ["# Access-rights matrix (RBAC)", "",
           "Generated from the route code by `python tests/rbac_scan.py --write`. `tests/test_rbac_matrix.py` fails if this file is out of date,",
           "if a route has no login check, or if a staff route does not name its roles. Backend checks are the real protection; the screens only hide menus.", "",
           f"{len(rows)} routes. Routes marked public: {sum('require_auth' not in r['guards'] for r in rows)}.", "",
           "| Method | Path | Who can call it | Extra rule checked inside | Writes audit log |", "|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['method']} | `{r['path']}` | {who(r)} | {OBJECT_RULES.get((r['method'], r['path']), '')} | {'yes' if r['audited'] else ''} |")
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    text = markdown()
    if "--write" in sys.argv:
        (ROOT / "docs" / "12_W7_RBAC_Matrix.md").write_text(text)
        print("written docs/12_W7_RBAC_Matrix.md")
    else:
        print(text)
