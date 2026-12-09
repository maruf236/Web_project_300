# Tamim Week 7: how to add (delete this note before committing)
All files are NEW. Unzip into the repo root.
1. Merge Sarwar's Weeks 6-7 pack FIRST: these checks read every route (trips, complaints, admin included). Without it the matrix test says the document is out of date.
2. Tests (no database): python -m unittest tests.test_rbac_matrix tests.test_rtm_references tests.test_frontend_backend_contract tests.test_response_shapes -v
   (the last two skip themselves if the frontend folder is not in the repository)
3. Database tests: python -m unittest tests.test_acceptance_db -v
4. After adding any route: python tests/rbac_scan.py --write   (refreshes docs/12_W7_RBAC_Matrix.md)
5. git add . -> git status (only your files) -> commit -> push your own branch.
