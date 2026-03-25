# main.py — Entry point for HabitTracker
import sys
import os

# When packaged with PyInstaller, adjust working dir
if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))

from database import get_db_path, init_db
from app import HabitTrackerApp


def main():
    db_path = get_db_path()
    init_db(db_path)

    app = HabitTrackerApp(db_path)
    app.mainloop()


if __name__ == "__main__":
    main()
