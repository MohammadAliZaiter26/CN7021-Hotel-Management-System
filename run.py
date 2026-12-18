"""Start the Hotel Management System as a local web app."""
import os
from dotenv import load_dotenv
load_dotenv()
from hotel.web import create_app
app = create_app()
if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=False)
