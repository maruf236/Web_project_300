import os
from app import create_app
app = create_app()
if __name__ == "__main__":
    # Local development only. In production use gunicorn (see Procfile); never run with debug on.
    app.run(port=int(os.getenv("PORT", "4000")), debug=os.getenv("FLASK_DEBUG", "0") == "1")
