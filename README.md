# HabitTracker

A desktop habit tracker that keeps its data on your own computer. Built with Python, CustomTkinter and SQLite.

## What it does

- **Dashboard:** tick off the habits due today and see this week at a glance.
- **Habits:** add, edit and delete habits, each due every day or on chosen weekdays.
- **Analytics:** 30-day completion overall and per habit, weekday patterns and a 16-week heatmap.
- **Insights:** a consistency grade and suggestions worked out by fixed rules. If [Ollama](https://ollama.com) is running, a local model can write a coaching note as well.
- **Schedule:** turns a list of goals into a timetable through OpenRouter. This needs your own API key.
- **Export:** the last 90 days as CSV, from Settings.

## Run

Python 3.10 or newer, with Tk (on Arch: `sudo pacman -S tk`; on Debian or Ubuntu: `sudo apt install python3-tk`).

```sh
pip install -r requirements.txt
python main.py
```

On Windows, `build.bat` makes a standalone app in `dist\HabitTracker\`.

## How the numbers work

Only scheduled days count. A Monday, Wednesday and Friday habit done on all three days scores 100%, and its streak carries over the days in between. Today counts towards a streak once it is done, and does not break one before that. A habit is measured over the whole period, so a new habit starts low and climbs.

## Your data

Everything is in one SQLite file: `%LOCALAPPDATA%\HabitTracker\habits.db` on Windows, `~/HabitTracker/habits.db` elsewhere. Two features send data out of the app:

- Schedule sends the goals you type to OpenRouter. The API key is stored unencrypted in the same file.
- The coaching note sends your habit names and statistics to Ollama on your own machine.

## Tests

```sh
pip install pytest
python -m pytest tests
```
