#!/usr/bin/env python3
"""
find-xargs-tutor: An interactive CLI app that teaches you find, xargs, sort, uniq,
cut, tr, tee, wc, paste, and pipeline combinations from basics to advanced.
No dependencies required -- just Python 3.6+.
"""

import subprocess
import tempfile
import os
import sys
import shutil
import textwrap
import re
import random

# ---- Colors -----------------------------------------------------------------

class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    UNDER   = "\033[4m"
    RED     = "\033[31m"
    GREEN   = "\033[32m"
    YELLOW  = "\033[33m"
    BLUE    = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN    = "\033[36m"
    WHITE   = "\033[37m"
    BG_GREEN  = "\033[42m"
    BG_RED    = "\033[41m"
    BG_BLUE   = "\033[44m"
    BG_YELLOW = "\033[43m"

def colored(text, *codes):
    return "".join(codes) + text + C.RESET

def banner():
    art = r"""
   +====================================================+
   |                                                      |
   |   __ _           _    __  ____ _ _ __ __ _ ___       |
   |  / _(_)_ __   __| |  / / __  _(_) '__/ _` / __|     |
   | | |_| | '_ \ / _` | / /   | | | | | | (_| \__ \     |
   |  \__|_|_| |_|\__,_|/_/    |_| |_|_|  \__, |___/     |
   |                                        |___/         |
   |   + sort, uniq, cut, tr, tee, wc, paste              |
   |                                                      |
   |        Interactive Pipeline Tools Tutor              |
   +====================================================+
"""
    print(colored(art, C.CYAN, C.BOLD))

# ---- Sandbox file system -----------------------------------------------------

SAMPLE_FILES = {
    "server.log": textwrap.dedent("""\
        2024-01-15 08:23:01 INFO  Server started on port 8080
        2024-01-15 08:23:05 INFO  Database connection established
        2024-01-15 08:24:12 WARN  High memory usage detected: 85%
        2024-01-15 08:25:33 ERROR Failed to process request /api/users
        2024-01-15 08:25:34 ERROR Stack trace: NullPointerException at line 42
        2024-01-15 08:26:01 INFO  Request processed: GET /api/health -> 200
        2024-01-15 08:27:15 WARN  Slow query detected: 3200ms
        2024-01-15 08:28:00 INFO  Cache cleared successfully
        2024-01-15 08:30:22 ERROR Connection timeout to upstream service
        2024-01-15 08:31:00 INFO  Retry succeeded for upstream connection
        2024-01-15 08:35:44 ERROR Disk space critical: /var/log at 95%
        2024-01-15 08:40:01 INFO  Scheduled backup completed
        2024-01-15 09:00:00 INFO  Health check passed
        2024-01-15 09:15:30 WARN  SSL certificate expires in 7 days
        2024-01-15 09:20:00 ERROR Authentication failed for user admin
    """),

    "data.csv": textwrap.dedent("""\
        name,department,salary,city,years
        Alice,Engineering,95000,Seattle,5
        Bob,Marketing,72000,Portland,3
        Charlie,Engineering,105000,Seattle,8
        Diana,Sales,68000,Austin,2
        Eve,Engineering,88000,Portland,4
        Frank,Marketing,75000,Austin,6
        Grace,Sales,71000,Seattle,3
        Hank,Engineering,112000,Portland,10
        Ivy,Marketing,69000,Austin,1
        Jack,Sales,82000,Seattle,7
        Kate,Engineering,97000,Portland,6
        Leo,Marketing,73000,Seattle,4
        Mona,Sales,78000,Austin,5
        Nate,Engineering,101000,Seattle,9
        Olivia,Marketing,76000,Portland,2
    """),

    "words.txt": textwrap.dedent("""\
        banana
        apple
        cherry
        apple
        date
        banana
        elderberry
        fig
        apple
        grape
        banana
        cherry
        date
        apple
        fig
        banana
        grape
        cherry
        elderberry
        apple
    """),

    "users.tsv": textwrap.dedent("""\
        uid\tusername\tshell\thome
        1001\talice\t/bin/bash\t/home/alice
        1002\tbob\t/bin/zsh\t/home/bob
        1003\tcharlie\t/bin/bash\t/home/charlie
        1004\tdiana\t/bin/fish\t/home/diana
        1005\teve\t/bin/bash\t/home/eve
        1006\tfrank\t/bin/zsh\t/home/frank
        1007\tgrace\t/bin/bash\t/home/grace
        1008\thank\t/bin/fish\t/home/hank
    """),

    "numbers.txt": textwrap.dedent("""\
        42
        17
        8
        95
        23
        64
        11
        87
        3
        56
        42
        71
        29
        42
        15
        88
        3
        64
        50
        42
    """),

    "colors.txt": textwrap.dedent("""\
        red
        blue
        green
        yellow
        orange
        purple
        red
        blue
        green
    """),

    "scores.txt": textwrap.dedent("""\
        Alice 95
        Bob 87
        Charlie 92
        Diana 78
        Eve 95
        Frank 88
        Grace 91
        Hank 85
        Ivy 92
        Jack 79
    """),
}

# Nested directory structure for find exercises
NESTED_FILES = {
    "project/src/main.py": textwrap.dedent("""\
        #!/usr/bin/env python3
        import os
        import sys

        def main():
            print("Hello, world!")
            return 0

        if __name__ == "__main__":
            sys.exit(main())
    """),

    "project/src/utils.py": textwrap.dedent("""\
        def add(a, b):
            return a + b

        def subtract(a, b):
            return a - b

        def multiply(a, b):
            return a * b
    """),

    "project/src/database.py": textwrap.dedent("""\
        import sqlite3

        class Database:
            def __init__(self, path):
                self.path = path

            def connect(self):
                self.conn = sqlite3.connect(self.path)

            def close(self):
                self.conn.close()
    """),

    "project/docs/README.md": textwrap.dedent("""\
        # My Project

        A sample project for the find/xargs tutor.

        ## Installation

        Run `pip install .` to install.

        ## Usage

        Run `python src/main.py` to start.
    """),

    "project/docs/API.md": textwrap.dedent("""\
        # API Reference

        ## Endpoints

        - GET /api/health
        - POST /api/users
        - PUT /api/users/:id
        - DELETE /api/users/:id
    """),

    "project/docs/CHANGELOG.md": textwrap.dedent("""\
        # Changelog

        ## v1.2.0
        - Added user authentication
        - Fixed database connection leak

        ## v1.1.0
        - Added API endpoints
        - Improved error handling

        ## v1.0.0
        - Initial release
    """),

    "project/logs/app.log": textwrap.dedent("""\
        2024-01-10 10:00:00 INFO Application started
        2024-01-10 10:05:00 WARN Memory usage high
        2024-01-10 10:10:00 ERROR Database timeout
        2024-01-10 10:15:00 INFO Request processed
        2024-01-10 10:20:00 INFO Application stopped
    """),

    "project/logs/error.log": textwrap.dedent("""\
        2024-01-10 10:10:00 ERROR Database timeout
        2024-01-11 14:30:00 ERROR File not found: /tmp/data.csv
        2024-01-12 09:45:00 ERROR Permission denied: /etc/shadow
    """),

    "project/logs/access.log": textwrap.dedent("""\
        192.168.1.1 GET /index.html 200
        192.168.1.2 POST /api/login 200
        10.0.0.5 GET /api/users 403
        192.168.1.1 GET /style.css 200
        10.0.0.5 DELETE /api/users/3 401
    """),

    "project/config/app.conf": textwrap.dedent("""\
        [server]
        host = 0.0.0.0
        port = 8080
        workers = 4

        [database]
        host = localhost
        port = 5432
        name = myapp

        [logging]
        level = INFO
        file = /var/log/app.log
    """),

    "project/config/deploy.conf": textwrap.dedent("""\
        [production]
        server = prod.example.com
        replicas = 3
        ssl = true

        [staging]
        server = staging.example.com
        replicas = 1
        ssl = false
    """),

    "project/setup.py": textwrap.dedent("""\
        from setuptools import setup

        setup(
            name="myproject",
            version="1.2.0",
            packages=["src"],
        )
    """),

    "project/Makefile": textwrap.dedent("""\
        .PHONY: test clean build

        test:
        \tpython -m pytest tests/

        clean:
        \trm -rf build/ dist/

        build:
        \tpython setup.py sdist
    """),

    "project/notes.txt": textwrap.dedent("""\
        TODO: Add unit tests
        TODO: Write deployment docs
        FIXME: Memory leak in database module
        NOTE: Review before release
    """),

    "project/data/report.csv": textwrap.dedent("""\
        month,revenue,expenses,profit
        Jan,50000,35000,15000
        Feb,52000,34000,18000
        Mar,48000,36000,12000
        Apr,55000,33000,22000
    """),

    "project/data/inventory.txt": textwrap.dedent("""\
        Widget-A 150 12.99
        Widget-B 75 24.50
        Gadget-X 200 8.75
        Gadget-Y 50 45.00
        Tool-Z 300 5.25
    """),

    "project/scripts/backup.sh": textwrap.dedent("""\
        #!/bin/bash
        DATE=$(date +%Y%m%d)
        tar czf backup-$DATE.tar.gz /var/data
        echo "Backup completed: backup-$DATE.tar.gz"
    """),

    "project/scripts/deploy.sh": textwrap.dedent("""\
        #!/bin/bash
        echo "Deploying to production..."
        git pull origin main
        pip install -r requirements.txt
        systemctl restart myapp
        echo "Deploy complete!"
    """),
}


# ---- Precomputed strings (backslashes not allowed in f-string exprs <3.12) ---

_TR_COMMA_TAB = colored("tr ',' '\\t'", C.GREEN)

# ---- Lessons -----------------------------------------------------------------

LESSONS = [
    # ==== Module 1: find Basics (5 lessons) ====
    {
        "module": "find Basics",
        "title": "Find by Name",
        "explanation": f"""
{colored("find", C.YELLOW, C.BOLD)} searches for files and directories in a directory tree.

{colored("Syntax:", C.BOLD)}  find {colored("PATH", C.CYAN)} {colored("-name", C.YELLOW)} {colored("FILENAME", C.GREEN)}

The simplest use: find a file by its exact name.
The search starts from PATH and recurses into subdirectories.
""",
        "file": "project/",
        "task": "Find the file named 'setup.py' starting from the project/ directory",
        "hint": "find project/ -name setup.py",
        "check": lambda out, cmd: "find" in cmd and "-name" in cmd and "setup.py" in out,
        "answer": "find project/ -name setup.py",
    },
    {
        "module": "find Basics",
        "title": "Find by Type: Files vs Directories",
        "explanation": f"""
Use {colored("-type", C.YELLOW, C.BOLD)} to find only files or only directories:

  {colored("-type f", C.GREEN)}  regular files only
  {colored("-type d", C.GREEN)}  directories only
  {colored("-type l", C.GREEN)}  symbolic links only

Example: find . {colored("-type d", C.GREEN)} lists all directories.
""",
        "file": "project/",
        "task": "Find all directories under project/ (use -type d)",
        "hint": "find project/ -type d",
        "check": lambda out, cmd: "find" in cmd and "-type" in cmd and "d" in cmd and "project/src" in out and "project/docs" in out,
        "answer": "find project/ -type d",
    },
    {
        "module": "find Basics",
        "title": "Wildcards with -name",
        "explanation": f"""
Use shell-style wildcards with {colored("-name", C.YELLOW, C.BOLD)}:

  {colored("-name '*.txt'", C.GREEN)}    files ending in .txt
  {colored("-name '*.py'", C.GREEN)}     files ending in .py
  {colored("-name 'test*'", C.GREEN)}    files starting with test

{colored("Important:", C.RED, C.BOLD)} Always quote the wildcard pattern so the shell
does not expand it before find sees it!
""",
        "file": "project/",
        "task": "Find all Python files (*.py) under project/",
        "hint": "find project/ -name '*.py'",
        "check": lambda out, cmd: "find" in cmd and "-name" in cmd and "*.py" in cmd and "main.py" in out and "utils.py" in out,
        "answer": "find project/ -name '*.py'",
    },
    {
        "module": "find Basics",
        "title": "Find in Specific Paths",
        "explanation": f"""
You can restrict {colored("find", C.YELLOW, C.BOLD)} to a specific subdirectory simply
by changing the starting path:

  find {colored("project/src", C.CYAN)} -name '*.py'     only search under src/
  find {colored("project/logs", C.CYAN)} -name '*.log'    only search under logs/

You can also use {colored("-path", C.YELLOW)} to match against the full path:
  find . {colored("-path '*/src/*.py'", C.GREEN)}
""",
        "file": "project/",
        "task": "Find all .log files under the project/logs/ directory",
        "hint": "find project/logs/ -name '*.log'",
        "check": lambda out, cmd: "find" in cmd and "log" in cmd and ("app.log" in out or "error.log" in out or "access.log" in out),
        "answer": "find project/logs/ -name '*.log'",
    },
    {
        "module": "find Basics",
        "title": "Controlling Depth: -maxdepth and -mindepth",
        "explanation": f"""
Control how deep find searches:

  {colored("-maxdepth N", C.YELLOW)}  do not descend more than N levels
  {colored("-mindepth N", C.YELLOW)}  skip results less than N levels deep

{colored("Examples:", C.BOLD)}
  find . -maxdepth 1 -type f    files in current dir only (no subdirs)
  find . -mindepth 2 -name '*.py'  .py files at least 2 levels deep
""",
        "file": "project/",
        "task": "Find all files (-type f) directly inside project/ only (maxdepth 1, not in subdirectories)",
        "hint": "find project/ -maxdepth 1 -type f",
        "check": lambda out, cmd: "find" in cmd and "-maxdepth" in cmd and "1" in cmd and "setup.py" in out and "src/" not in out,
        "answer": "find project/ -maxdepth 1 -type f",
    },

    # ==== Module 2: find Advanced (4 lessons) ====
    {
        "module": "find Advanced",
        "title": "Find by Size",
        "explanation": f"""
Use {colored("-size", C.YELLOW, C.BOLD)} to find files by their size:

  {colored("-size +100c", C.GREEN)}   larger than 100 bytes  (c = bytes)
  {colored("-size -1k", C.GREEN)}     smaller than 1 kilobyte (k = kilobytes)
  {colored("-size +1M", C.GREEN)}     larger than 1 megabyte  (M = megabytes)

The + means "greater than", - means "less than", no prefix means exactly.

{colored("Note:", C.DIM)} In our sandbox, all files are small. We will look for files
larger than 100 bytes.
""",
        "file": "project/",
        "task": "Find all regular files under project/ that are larger than 100 bytes (-size +100c)",
        "hint": "find project/ -type f -size +100c",
        "check": lambda out, cmd: "find" in cmd and "-size" in cmd and "+100c" in cmd and ".py" in out,
        "answer": "find project/ -type f -size +100c",
    },
    {
        "module": "find Advanced",
        "title": "Find by Modification Time",
        "explanation": f"""
Use {colored("-mtime", C.YELLOW, C.BOLD)} to find files by modification time (in days):

  {colored("-mtime -7", C.GREEN)}    modified less than 7 days ago
  {colored("-mtime +30", C.GREEN)}   modified more than 30 days ago
  {colored("-mtime 0", C.GREEN)}     modified today

There is also {colored("-mmin", C.YELLOW)} for minutes:
  {colored("-mmin -60", C.GREEN)}    modified in the last 60 minutes

{colored("Note:", C.DIM)} Our sandbox files were just created, so they were all modified
within the last day.
""",
        "file": "project/",
        "task": "Find all files under project/ modified within the last 7 days (-mtime -7)",
        "hint": "find project/ -type f -mtime -7",
        "check": lambda out, cmd: "find" in cmd and "-mtime" in cmd and "-7" in cmd and len(out.strip().splitlines()) >= 3,
        "answer": "find project/ -type f -mtime -7",
    },
    {
        "module": "find Advanced",
        "title": "Find by Permissions",
        "explanation": f"""
Use {colored("-perm", C.YELLOW, C.BOLD)} to find files by their permissions:

  {colored("-perm 644", C.GREEN)}     exactly permission 644
  {colored("-perm -u+x", C.GREEN)}    user has execute permission (at least)
  {colored("-perm /u+x", C.GREEN)}    user has execute permission (any match)

You can also use {colored("-executable", C.YELLOW)} as a shortcut to find
files that are executable by the current user.

{colored("Tip:", C.DIM)} Shell scripts (.sh) are often made executable.
""",
        "file": "project/",
        "task": "Find all files under project/ that have the name pattern '*.sh' (our stand-in for executable scripts)",
        "hint": "find project/ -name '*.sh'",
        "check": lambda out, cmd: "find" in cmd and (".sh" in cmd or "-perm" in cmd or "-executable" in cmd) and ("backup.sh" in out or "deploy.sh" in out),
        "answer": "find project/ -name '*.sh'",
    },
    {
        "module": "find Advanced",
        "title": "Combining Tests: -and, -or, -not",
        "explanation": f"""
Combine multiple find tests with logical operators:

  {colored("-and", C.YELLOW)} (or just space)  both must be true  (default)
  {colored("-or", C.YELLOW)}                   either can be true
  {colored("-not", C.YELLOW)} (or !)            negate a test

{colored("Examples:", C.BOLD)}
  find . -name '*.py' -or -name '*.sh'    .py OR .sh files
  find . -type f -not -name '*.log'        files that are NOT .log
  find . \\( -name '*.py' -or -name '*.md' \\) -type f

{colored("Note:", C.RED, C.BOLD)} Use \\( and \\) to group with -or, because -and binds tighter.
""",
        "file": "project/",
        "task": "Find all files under project/ that are NOT .log files (use -not -name '*.log' with -type f)",
        "hint": "find project/ -type f -not -name '*.log'",
        "check": lambda out, cmd: "find" in cmd and ("-not" in cmd or "!" in cmd) and ".log" not in out and "main.py" in out,
        "answer": "find project/ -type f -not -name '*.log'",
    },

    # ==== Module 3: sort & uniq (3 lessons) ====
    {
        "module": "sort & uniq",
        "title": "Basic sort and Reverse Sort",
        "explanation": f"""
{colored("sort", C.YELLOW, C.BOLD)} sorts lines of text alphabetically by default.

{colored("Syntax:", C.BOLD)}  sort {colored("[OPTIONS]", C.YELLOW)} {colored("FILE", C.CYAN)}

Key flags:
  {colored("-r", C.GREEN)}   reverse order (Z to A, or largest first)
  {colored("-n", C.GREEN)}   numeric sort (so 9 < 10, not 9 > 10)
  {colored("-u", C.GREEN)}   unique -- remove duplicate lines while sorting

Example: sort words.txt   -- alphabetical sort
         sort -r words.txt -- reverse alphabetical
""",
        "file": "words.txt",
        "task": "Sort the words in words.txt in alphabetical order",
        "hint": "sort words.txt",
        "check": lambda out, cmd: "sort" in cmd and "words.txt" in cmd and out.strip().splitlines()[0].strip() == "apple",
        "answer": "sort words.txt",
    },
    {
        "module": "sort & uniq",
        "title": "Sort by Field (-k) and Numeric Sort (-n)",
        "explanation": f"""
{colored("-k N", C.YELLOW, C.BOLD)} sorts by the Nth field (whitespace-separated by default).
{colored("-n", C.YELLOW, C.BOLD)} sorts numerically instead of lexicographically.
{colored("-t", C.YELLOW, C.BOLD)} sets the field delimiter (like -t',' for CSV).

{colored("Examples:", C.BOLD)}
  sort -k2 file.txt          sort by 2nd field
  sort -t',' -k3 -n data.csv sort CSV by 3rd field numerically
  sort -k2 -n -r scores.txt  sort by 2nd field, numeric, reversed

{colored("Combining:", C.DIM)} -k2 -n -r means: field 2, numeric, reversed (highest first).
""",
        "file": "scores.txt",
        "task": "Sort scores.txt by the second field (score) numerically in reverse order (highest first)",
        "hint": "sort -k2 -n -r scores.txt",
        "check": lambda out, cmd: "sort" in cmd and "-k" in cmd and "-n" in cmd and "-r" in cmd and out.strip().splitlines()[0].strip().startswith(("Alice", "Eve")),
        "answer": "sort -k2 -n -r scores.txt",
    },
    {
        "module": "sort & uniq",
        "title": "uniq Basics and Counting (-c)",
        "explanation": f"""
{colored("uniq", C.YELLOW, C.BOLD)} removes {colored("adjacent", C.RED, C.BOLD)} duplicate lines.
This means you almost always {colored("sort first", C.BOLD)}, then pipe to uniq.

Key flags:
  {colored("-c", C.GREEN)}   prefix lines with count of occurrences
  {colored("-d", C.GREEN)}   only show duplicated lines
  {colored("-u", C.GREEN)}   only show unique (non-duplicated) lines

{colored("Classic pattern:", C.BOLD)}  sort FILE | uniq -c | sort -rn
This gives you a frequency count, most common first.
""",
        "file": "words.txt",
        "task": "Count how many times each word appears in words.txt (sort, then uniq -c, then sort by count descending)",
        "hint": "sort words.txt | uniq -c | sort -rn",
        "check": lambda out, cmd: "|" in cmd and "sort" in cmd and "uniq" in cmd and "-c" in cmd and "apple" in out,
        "answer": "sort words.txt | uniq -c | sort -rn",
    },

    # ==== Module 4: cut & tr (3 lessons) ====
    {
        "module": "cut & tr",
        "title": "cut by Delimiter and Field",
        "explanation": f"""
{colored("cut", C.YELLOW, C.BOLD)} extracts sections from each line of input.

{colored("Key flags:", C.BOLD)}
  {colored("-d DELIM", C.GREEN)}   set the field delimiter (default: TAB)
  {colored("-f N", C.GREEN)}       select field N (or N-M for a range, or N,M for multiple)

{colored("Examples:", C.BOLD)}
  cut -d',' -f1 data.csv       first field of a CSV
  cut -d',' -f1,3 data.csv     fields 1 and 3
  cut -d':' -f1,7 /etc/passwd  username and shell

{colored("Tip:", C.DIM)} For CSV files, use -d',' to split on commas.
""",
        "file": "data.csv",
        "task": "Extract just the name and salary columns (fields 1 and 3) from data.csv using comma as delimiter",
        "hint": "cut -d',' -f1,3 data.csv",
        "check": lambda out, cmd: "cut" in cmd and "-d" in cmd and "-f" in cmd and ("1,3" in cmd or "1, 3" in cmd) and "Alice" in out and "95000" in out and "Engineering" not in out,
        "answer": "cut -d',' -f1,3 data.csv",
    },
    {
        "module": "cut & tr",
        "title": "cut by Character Position",
        "explanation": f"""
Use {colored("-c", C.YELLOW, C.BOLD)} to extract by character positions:

  {colored("-c1-10", C.GREEN)}     characters 1 through 10
  {colored("-c5-", C.GREEN)}       character 5 to end of line
  {colored("-c-20", C.GREEN)}      first 20 characters

{colored("Examples:", C.BOLD)}
  cut -c1-10 server.log      first 10 characters (the date)
  cut -c12-19 server.log     characters 12-19 (the time)

This is great for fixed-width formatted data like log files.
""",
        "file": "server.log",
        "task": "Extract just the date portion (first 10 characters) from each line in server.log",
        "hint": "cut -c1-10 server.log",
        "check": lambda out, cmd: "cut" in cmd and "-c" in cmd and "2024-01-15" in out and "INFO" not in out and "ERROR" not in out,
        "answer": "cut -c1-10 server.log",
    },
    {
        "module": "cut & tr",
        "title": "tr for Translation, Deletion, and Squeezing",
        "explanation": f"""
{colored("tr", C.YELLOW, C.BOLD)} translates, deletes, or squeezes characters.
It reads from {colored("stdin only", C.RED, C.BOLD)} (no filename argument -- use pipes).

{colored("Usage:", C.BOLD)}
  {colored("tr 'a-z' 'A-Z'", C.GREEN)}        lowercase to uppercase
  {colored("tr -d '0-9'", C.GREEN)}            delete all digits
  {colored("tr -s ' '", C.GREEN)}              squeeze repeated spaces into one
  {_TR_COMMA_TAB}            replace commas with tabs

{colored("Examples:", C.BOLD)}
  cat file.txt | tr 'a-z' 'A-Z'    convert to uppercase
  cat file.txt | tr -d ','          remove all commas
  echo "hello   world" | tr -s ' '  squeeze spaces
""",
        "file": "words.txt",
        "task": "Convert all words in words.txt to uppercase using tr (pipe cat into tr)",
        "hint": "cat words.txt | tr 'a-z' 'A-Z'",
        "check": lambda out, cmd: "tr" in cmd and "|" in cmd and "APPLE" in out and "BANANA" in out,
        "answer": "cat words.txt | tr 'a-z' 'A-Z'",
    },

    # ==== Module 5: wc, tee & paste (3 lessons) ====
    {
        "module": "wc, tee & paste",
        "title": "wc: Counting Lines, Words, and Characters",
        "explanation": f"""
{colored("wc", C.YELLOW, C.BOLD)} counts lines, words, and characters (bytes).

{colored("Flags:", C.BOLD)}
  {colored("-l", C.GREEN)}   count lines only
  {colored("-w", C.GREEN)}   count words only
  {colored("-c", C.GREEN)}   count bytes only
  {colored("-m", C.GREEN)}   count characters only

{colored("Examples:", C.BOLD)}
  wc -l server.log          how many lines in the log?
  wc -w words.txt            how many words?
  cat file | wc -l           count lines from a pipe

With no flags, wc prints all three: lines, words, bytes.
""",
        "file": "server.log",
        "task": "Count the number of lines in server.log using wc",
        "hint": "wc -l server.log",
        "check": lambda out, cmd: "wc" in cmd and "-l" in cmd and "15" in out,
        "answer": "wc -l server.log",
    },
    {
        "module": "wc, tee & paste",
        "title": "tee: Splitting Output to File and Screen",
        "explanation": f"""
{colored("tee", C.YELLOW, C.BOLD)} reads from stdin and writes to {colored("both", C.BOLD)} stdout AND a file.
It is like a T-splitter in a pipe.

{colored("Syntax:", C.BOLD)}  command | tee {colored("OUTFILE", C.GREEN)}
{colored("Flags:", C.BOLD)}   {colored("-a", C.GREEN)}  append to file instead of overwriting

{colored("Examples:", C.BOLD)}
  sort words.txt | tee sorted_output.txt
  echo "hello" | tee log.txt | tr 'a-z' 'A-Z'

The output still flows through the pipe, so you can chain more commands.
tee is perfect for logging intermediate results in a pipeline.
""",
        "file": "words.txt",
        "task": "Sort words.txt and use tee to save the sorted output to a file called sorted_words.txt while also displaying it",
        "hint": "sort words.txt | tee sorted_words.txt",
        "check": lambda out, cmd: "tee" in cmd and "sort" in cmd and "|" in cmd and "apple" in out,
        "answer": "sort words.txt | tee sorted_words.txt",
    },
    {
        "module": "wc, tee & paste",
        "title": "paste: Merging Files Side by Side",
        "explanation": f"""
{colored("paste", C.YELLOW, C.BOLD)} merges lines of files side by side (horizontally),
separated by tabs (default) or a custom delimiter.

{colored("Syntax:", C.BOLD)}  paste {colored("[OPTIONS]", C.YELLOW)} {colored("FILE1", C.GREEN)} {colored("FILE2", C.GREEN)}
{colored("Flags:", C.BOLD)}   {colored("-d DELIM", C.GREEN)}  use DELIM instead of tab

{colored("Examples:", C.BOLD)}
  paste file1.txt file2.txt          tab-separated merge
  paste -d',' file1.txt file2.txt    comma-separated merge
  paste -s file.txt                  serial: all lines into one row

Great for combining data from separate files into columns.
""",
        "file": "colors.txt",
        "task": "Merge words.txt and colors.txt side by side using paste",
        "hint": "paste words.txt colors.txt",
        "check": lambda out, cmd: "paste" in cmd and "words.txt" in cmd and "colors.txt" in cmd and "banana" in out and "red" in out,
        "answer": "paste words.txt colors.txt",
    },

    # ==== Module 6: xargs Power (2 lessons) ====
    {
        "module": "xargs Power",
        "title": "Basic xargs from Pipe",
        "explanation": f"""
{colored("xargs", C.YELLOW, C.BOLD)} reads items from stdin and executes a command with
those items as arguments.

{colored("Syntax:", C.BOLD)}  command1 | xargs {colored("command2", C.GREEN)}

{colored("Examples:", C.BOLD)}
  echo "file1.txt file2.txt" | xargs wc -l
  cat filelist.txt | xargs cat

By default xargs appends all items as arguments to one command.
This is powerful for batch operations.

{colored("Key flag:", C.BOLD)}
  {colored("-n N", C.GREEN)}   pass at most N arguments per command invocation
""",
        "file": "project/",
        "task": "Use find to get all .py files under project/ and pipe to xargs to count their lines with wc -l",
        "hint": "find project/ -name '*.py' | xargs wc -l",
        "check": lambda out, cmd: "xargs" in cmd and "wc" in cmd and "|" in cmd and "total" in out,
        "answer": "find project/ -name '*.py' | xargs wc -l",
    },
    {
        "module": "xargs Power",
        "title": "xargs -I{} for Placement Control",
        "explanation": f"""
{colored("-I{{}}", C.YELLOW, C.BOLD)} lets you control exactly where each argument is placed.
The placeholder {{}} is replaced with each input item.

{colored("Syntax:", C.BOLD)}  command | xargs -I{{}} {colored("command {{}}", C.GREEN)}

{colored("Examples:", C.BOLD)}
  find . -name '*.log' | xargs -I{{}} echo "Found: {{}}"
  cat urls.txt | xargs -I{{}} curl {{}}

With -I{{}}, xargs runs the command once per input line,
placing that line where {{}} appears.
""",
        "file": "project/",
        "task": "Find all .conf files under project/ and use xargs -I{} to echo 'Config: {}' for each one",
        "hint": "find project/ -name '*.conf' | xargs -I{} echo 'Config: {}'",
        "check": lambda out, cmd: "xargs" in cmd and "-I" in cmd and "Config:" in out and ".conf" in out,
        "answer": "find project/ -name '*.conf' | xargs -I{} echo 'Config: {}'",
    },

    # ==== Module 7: Pipeline Challenges (4 lessons) ====
    {
        "module": "Pipeline Challenges",
        "title": "find + xargs + grep: Searching Through Files",
        "explanation": f"""
{colored("Challenge!", C.MAGENTA, C.BOLD)} Combine find, xargs, and grep to search
for text across specific file types.

The classic pattern:
  find PATH -name 'PATTERN' | xargs grep 'TEXT'

This is one of the most useful combinations in Unix:
1. {colored("find", C.YELLOW)} locates the files you care about
2. {colored("xargs", C.YELLOW)} feeds them to grep
3. {colored("grep", C.YELLOW)} searches inside each file
""",
        "file": "project/",
        "task": "Find all .py files under project/ and search them for the word 'import' using find + xargs + grep",
        "hint": "find project/ -name '*.py' | xargs grep 'import'",
        "check": lambda out, cmd: "find" in cmd and "xargs" in cmd and "grep" in cmd and "|" in cmd and "import" in out,
        "answer": "find project/ -name '*.py' | xargs grep 'import'",
    },
    {
        "module": "Pipeline Challenges",
        "title": "Log Analysis with cut + sort + uniq",
        "explanation": f"""
{colored("Log analysis challenge!", C.MAGENTA, C.BOLD)} A very common sysadmin task:
figure out the most frequent log levels in a log file.

{colored("Strategy:", C.BOLD)}
1. Use {colored("cut", C.YELLOW)} or {colored("awk", C.YELLOW)} to extract the field you want
2. {colored("sort", C.YELLOW)} the extracted values
3. {colored("uniq -c", C.YELLOW)} to count them
4. {colored("sort -rn", C.YELLOW)} to rank by frequency

The log level in server.log is the 3rd whitespace-separated field.
""",
        "file": "server.log",
        "task": "Extract the log level (3rd field) from server.log, count occurrences of each level, and sort by frequency (most common first)",
        "hint": "awk '{print $3}' server.log | sort | uniq -c | sort -rn",
        "check": lambda out, cmd: "|" in cmd and "sort" in cmd and "uniq" in cmd and "-c" in cmd and "INFO" in out and "ERROR" in out,
        "answer": "awk '{print $3}' server.log | sort | uniq -c | sort -rn",
    },
    {
        "module": "Pipeline Challenges",
        "title": "Data Extraction Chain: CSV Analysis",
        "explanation": f"""
{colored("Data extraction challenge!", C.MAGENTA, C.BOLD)} Pull insights from CSV data
using a chain of pipeline tools.

{colored("Strategy:", C.BOLD)}
1. Use {colored("cut", C.YELLOW)} to extract the department column from data.csv
2. Skip the header with {colored("tail -n +2", C.YELLOW)} (start at line 2)
3. {colored("sort | uniq -c", C.YELLOW)} to count employees per department
4. {colored("sort -rn", C.YELLOW)} to rank departments by headcount

The department is field 2 in the comma-separated data.csv.
""",
        "file": "data.csv",
        "task": "Count how many employees are in each department in data.csv (skip the header, extract department, count and sort)",
        "hint": "tail -n +2 data.csv | cut -d',' -f2 | sort | uniq -c | sort -rn",
        "check": lambda out, cmd: "|" in cmd and "sort" in cmd and "uniq" in cmd and "Engineering" in out and "Marketing" in out and "Sales" in out,
        "answer": "tail -n +2 data.csv | cut -d',' -f2 | sort | uniq -c | sort -rn",
    },
    {
        "module": "Pipeline Challenges",
        "title": "File Management Workflow",
        "explanation": f"""
{colored("Final challenge!", C.RED, C.BOLD)} Combine everything for a real-world workflow.

Let us find all .md files under project/, then for each file,
count the number of lines using a pipeline.

{colored("Strategy:", C.BOLD)}
1. {colored("find", C.YELLOW)} to locate .md files
2. Pipe to {colored("xargs wc -l", C.YELLOW)} to count lines per file
3. Pipe to {colored("sort -n", C.YELLOW)} to sort by line count

This is a real pattern used to find the longest or shortest files
in a project.
""",
        "file": "project/",
        "task": "Find all .md files under project/, count their lines with wc -l, and sort numerically",
        "hint": "find project/ -name '*.md' | xargs wc -l | sort -n",
        "check": lambda out, cmd: "find" in cmd and "|" in cmd and "wc" in cmd and "sort" in cmd and ("README" in out or "API" in out or "CHANGELOG" in out),
        "answer": "find project/ -name '*.md' | xargs wc -l | sort -n",
    },
]


# ---- State -------------------------------------------------------------------

class TutorState:
    def __init__(self):
        self.current_lesson = 0
        self.score = 0
        self.total_attempts = 0
        self.hints_used = 0
        self.lessons_passed = []
        self.sandbox_dir = None

    def create_sandbox(self):
        self.sandbox_dir = tempfile.mkdtemp(prefix="find_xargs_tutor_")
        # Create top-level sample files
        for name, content in SAMPLE_FILES.items():
            path = os.path.join(self.sandbox_dir, name)
            with open(path, "w") as f:
                f.write(content)
        # Create nested directory structure
        for relpath, content in NESTED_FILES.items():
            path = os.path.join(self.sandbox_dir, relpath)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(content)
        return self.sandbox_dir

    def cleanup(self):
        if self.sandbox_dir and os.path.exists(self.sandbox_dir):
            shutil.rmtree(self.sandbox_dir)


# ---- UI Helpers --------------------------------------------------------------

def clear_screen():
    os.system("clear" if os.name != "nt" else "cls")

def term_width():
    return shutil.get_terminal_size((80, 24)).columns

def hr(char="~", color=C.DIM):
    print(colored(char * min(term_width(), 70), color))

def print_wrapped(text, indent=0):
    width = min(term_width() - indent, 68)
    for line in text.split("\n"):
        if line.strip() == "":
            print()
        else:
            wrapped = textwrap.fill(line, width=width, subsequent_indent=" " * indent)
            print(wrapped)

def progress_bar(current, total, width=30):
    filled = int(width * current / total) if total > 0 else 0
    bar = colored("*" * filled, C.GREEN) + colored("." * (width - filled), C.DIM)
    pct = int(100 * current / total) if total > 0 else 0
    return f"[{bar}] {pct}% ({current}/{total})"

def print_file_preview(filepath, max_lines=12):
    """Show a preview of the file content."""
    if os.path.isdir(filepath):
        print(colored(f"\n  Directory: {os.path.basename(filepath)}/", C.CYAN, C.BOLD))
        hr(".")
        for item in sorted(os.listdir(filepath)):
            item_path = os.path.join(filepath, item)
            if os.path.isdir(item_path):
                print(f"    {colored(item + '/', C.BLUE, C.BOLD)}")
            else:
                print(f"    {item}")
        hr(".")
        return

    try:
        with open(filepath, "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return

    print(colored(f"\n  File: {os.path.basename(filepath)}", C.CYAN, C.BOLD))
    hr(".")
    for i, line in enumerate(lines[:max_lines], 1):
        num = colored(f"  {i:>3} ", C.DIM)
        print(f"{num}{colored('|', C.DIM)} {line.rstrip()}")
    if len(lines) > max_lines:
        print(colored(f"       ... ({len(lines) - max_lines} more lines)", C.DIM))
    hr(".")

def print_directory_tree(root, prefix="    ", max_depth=3, _depth=0):
    """Print a directory tree."""
    if _depth > max_depth:
        return
    entries = sorted(os.listdir(root))
    dirs = [e for e in entries if os.path.isdir(os.path.join(root, e))]
    files = [e for e in entries if not os.path.isdir(os.path.join(root, e))]
    for d in dirs:
        print(f"{prefix}{colored(d + '/', C.BLUE, C.BOLD)}")
        print_directory_tree(os.path.join(root, d), prefix + "  ", max_depth, _depth + 1)
    for f in files:
        print(f"{prefix}{f}")


# ---- Safe command runner -----------------------------------------------------

ALLOWED_COMMANDS = {
    "find", "sort", "uniq", "cut", "tr", "tee", "wc", "paste",
    "xargs", "head", "tail", "grep", "awk", "sed", "cat", "ls", "echo",
}

BLOCKED_COMMANDS = {
    "rm", "mv", "cp", "chmod", "chown", "chgrp", "dd", "mkfs",
    "fdisk", "mount", "umount", "kill", "killall", "shutdown",
    "reboot", "poweroff", "sudo", "su", "bash", "sh", "zsh",
    "python", "python3", "perl", "ruby", "node", "wget", "curl",
}

def run_command(cmd, cwd):
    """Execute a command safely in the sandbox."""
    stripped = cmd.strip()
    if not stripped:
        return None, "Empty command."

    # Split on pipes and check each command
    parts = stripped.split("|")

    for part in parts:
        part_stripped = part.strip()
        if not part_stripped:
            continue
        # Get the base command name
        tokens = part_stripped.split()
        base_cmd = tokens[0] if tokens else ""

        if base_cmd in BLOCKED_COMMANDS:
            return None, f"Command '{base_cmd}' is not allowed in this sandbox (destructive operation)."

        if base_cmd not in ALLOWED_COMMANDS:
            return None, f"Command '{base_cmd}' is not in the allowed list. Allowed: {', '.join(sorted(ALLOWED_COMMANDS))}"

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = result.stdout
        if result.returncode != 0 and not output:
            stderr = result.stderr.strip()
            if stderr:
                return None, f"Command error: {stderr}"
            return "", None
        return output, None
    except subprocess.TimeoutExpired:
        return None, "Command timed out (10s limit)"
    except Exception as e:
        return None, f"Error: {e}"


# ---- Main UI Screens ---------------------------------------------------------

MODULE_COLORS = {
    "find Basics": C.GREEN,
    "find Advanced": C.BLUE,
    "sort & uniq": C.YELLOW,
    "cut & tr": C.MAGENTA,
    "wc, tee & paste": C.CYAN,
    "xargs Power": C.RED,
    "Pipeline Challenges": C.WHITE,
}

def show_lesson(state):
    lesson = LESSONS[state.current_lesson]
    idx = state.current_lesson
    total = len(LESSONS)

    clear_screen()

    # Header
    module_color = MODULE_COLORS.get(lesson["module"], C.WHITE)

    mod_name = lesson["module"]
    print(f"\n  {colored(f'[{mod_name}]', module_color, C.BOLD)}  Lesson {idx + 1}/{total}")
    print(f"  {colored(lesson['title'], C.WHITE, C.BOLD)}")
    print(f"  {progress_bar(len(state.lessons_passed), total)}")
    hr()

    # Explanation
    print(lesson["explanation"])
    hr()

    # File preview
    file_val = lesson["file"]
    if file_val not in ("*", "."):
        filepath = os.path.join(state.sandbox_dir, file_val)
        if os.path.isdir(filepath):
            print(colored(f"\n  Directory structure: {file_val}", C.CYAN, C.BOLD))
            hr(".")
            print_directory_tree(filepath)
            hr(".")
        else:
            print_file_preview(filepath)

    # Task
    print(f"\n  {colored('TASK:', C.YELLOW, C.BOLD)} {lesson['task']}")
    if file_val not in ("*", "."):
        print(colored(f"  (working with: {file_val})", C.DIM))
    else:
        print(colored("  (working in the sandbox directory with all files)", C.DIM))
    print()


def show_main_menu(state):
    clear_screen()
    banner()

    total = len(LESSONS)
    passed = len(state.lessons_passed)

    print(f"  {colored('Progress:', C.BOLD)} {progress_bar(passed, total)}")
    print(f"  {colored('Score:', C.BOLD)}    {state.score} points")
    if state.total_attempts > 0:
        accuracy = int(100 * passed / state.total_attempts)
        print(f"  {colored('Accuracy:', C.BOLD)}  {accuracy}%")
    print()
    hr()

    # Module overview
    modules = {}
    for i, lesson in enumerate(LESSONS):
        mod = lesson["module"]
        if mod not in modules:
            modules[mod] = []
        modules[mod].append(i)

    print(colored("\n  MODULES:\n", C.BOLD))
    for mod, indices in modules.items():
        color = MODULE_COLORS.get(mod, C.WHITE)
        done = sum(1 for i in indices if i in state.lessons_passed)
        status = colored(" DONE ", C.GREEN, C.BOLD) if done == len(indices) else f" {done}/{len(indices)} "
        print(f"    {colored(mod, color, C.BOLD):40s}  [{status}]")
        for i in indices:
            if i in state.lessons_passed:
                mark = colored("  [x]", C.GREEN)
            elif i == state.current_lesson:
                mark = colored("  [>]", C.YELLOW, C.BOLD)
            else:
                mark = colored("  [ ]", C.DIM)
            print(f"      {mark} {i + 1}. {LESSONS[i]['title']}")
    print()
    hr()

    print(colored("\n  COMMANDS:", C.BOLD))
    print(f"    {colored('s', C.YELLOW, C.BOLD)}tart   -- Start/continue lessons from where you left off")
    print(f"    {colored('j', C.YELLOW, C.BOLD)}ump N  -- Jump to lesson N")
    print(f"    {colored('f', C.YELLOW, C.BOLD)}ree    -- Free practice mode (open sandbox)")
    print(f"    {colored('q', C.YELLOW, C.BOLD)}uit    -- Exit")
    print()


def free_mode(state):
    clear_screen()
    print(colored("\n  FREE PRACTICE MODE", C.CYAN, C.BOLD))
    hr()
    print(f"""
  You have a sandbox with these files:
""")
    for name in sorted(SAMPLE_FILES.keys()):
        filepath = os.path.join(state.sandbox_dir, name)
        lines = sum(1 for _ in open(filepath))
        print(f"    {colored(name, C.GREEN):30s}  ({lines} lines)")

    print(f"\n  And a project/ directory tree:")
    print_directory_tree(os.path.join(state.sandbox_dir, "project"), prefix="    ", max_depth=2)

    print(f"""
  Try any command you want! Experiment freely.
  Allowed: find, sort, uniq, cut, tr, tee, wc, paste, xargs,
           head, tail, grep, awk, sed, cat, ls, echo

  Commands:
    {colored('peek', C.YELLOW)} FILENAME  -- Preview a file
    {colored('tree', C.YELLOW)}           -- Show directory tree
    {colored('back', C.YELLOW)}           -- Return to menu
    {colored('help', C.YELLOW)}           -- Quick cheatsheet
""")
    hr()

    while True:
        try:
            cmd = input(colored("\n  sandbox> ", C.CYAN, C.BOLD)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if not cmd:
            continue
        if cmd in ("back", "exit", "quit", "menu"):
            return
        if cmd == "help":
            show_cheatsheet()
            continue
        if cmd == "tree":
            print()
            print_directory_tree(state.sandbox_dir, max_depth=3)
            print()
            continue
        if cmd.startswith("peek "):
            fname = cmd[5:].strip()
            filepath = os.path.join(state.sandbox_dir, fname)
            if os.path.exists(filepath):
                print_file_preview(filepath, max_lines=30)
            else:
                print(colored(f"  File not found: {fname}", C.RED))
                print(colored(f"  Top-level files: {', '.join(sorted(SAMPLE_FILES.keys()))}", C.DIM))
            continue

        output, error = run_command(cmd, state.sandbox_dir)
        if error:
            print(colored(f"  {error}", C.RED))
        elif output:
            for line in output.rstrip().split("\n"):
                print(f"  {line}")
        else:
            print(colored("  (no output)", C.DIM))


def show_cheatsheet():
    print(f"""
{colored("  PIPELINE TOOLS CHEATSHEET", C.YELLOW, C.BOLD)}
{colored("  =========================", C.YELLOW)}

  {colored("find:", C.BOLD)}
    find PATH -name 'PATTERN'     Find by name
    find PATH -type f/d           Find files or directories
    find PATH -size +1M           Find by size
    find PATH -mtime -7           Modified within 7 days
    find PATH -maxdepth N         Limit search depth
    find PATH -not -name '*.log'  Negate a condition
    find ... -or ...              Logical OR

  {colored("sort:", C.BOLD)}
    sort FILE                     Alphabetical sort
    sort -n FILE                  Numeric sort
    sort -r FILE                  Reverse sort
    sort -k N FILE                Sort by field N
    sort -t',' -k2 FILE           Sort CSV by field 2
    sort -u FILE                  Sort and deduplicate

  {colored("uniq:", C.BOLD)}
    uniq FILE                     Remove adjacent duplicates
    uniq -c FILE                  Count occurrences
    uniq -d FILE                  Show only duplicates
    sort FILE | uniq -c | sort -rn   Frequency count

  {colored("cut:", C.BOLD)}
    cut -d',' -f1,3 FILE          Fields 1 and 3, comma-delimited
    cut -c1-10 FILE               Characters 1 through 10
    cut -f2 FILE                  Field 2 (tab-delimited default)

  {colored("tr:", C.BOLD)}
    tr 'a-z' 'A-Z'               Lowercase to uppercase
    tr -d '0-9'                   Delete all digits
    tr -s ' '                     Squeeze repeated spaces
    tr ',' '\\t'                   Replace commas with tabs

  {colored("wc:", C.BOLD)}
    wc -l FILE                    Count lines
    wc -w FILE                    Count words
    wc -c FILE                    Count bytes

  {colored("tee:", C.BOLD)}
    cmd | tee FILE                Write to file AND stdout
    cmd | tee -a FILE             Append to file AND stdout

  {colored("paste:", C.BOLD)}
    paste FILE1 FILE2             Merge files side by side
    paste -d',' FILE1 FILE2       Custom delimiter
    paste -s FILE                 Serial (one row per file)

  {colored("xargs:", C.BOLD)}
    cmd | xargs COMMAND           Run command with piped args
    cmd | xargs -I{{}} CMD {{}}      Place args at {{}}
    cmd | xargs -n N CMD          N args per invocation
""")


def show_completion(state):
    clear_screen()
    total = len(LESSONS)
    score = state.score

    print(colored("""
   +====================================================+
   |                                                      |
   |            CONGRATULATIONS!                          |
   |                                                      |
   |   You have completed all pipeline tool lessons!      |
   |                                                      |
   +====================================================+
""", C.GREEN, C.BOLD))

    grade = "S" if score >= total * 10 else "A" if score >= total * 8 else "B" if score >= total * 5 else "C"
    grade_color = {
        "S": C.YELLOW,
        "A": C.GREEN,
        "B": C.BLUE,
        "C": C.WHITE,
    }[grade]

    print(f"  {colored('Final Score:', C.BOLD)}  {score} / {total * 10} points")
    print(f"  {colored('Grade:', C.BOLD)}        {colored(grade, grade_color, C.BOLD)}")
    print(f"  {colored('Hints Used:', C.BOLD)}   {state.hints_used}")
    print(f"  {colored('Accuracy:', C.BOLD)}     {int(100 * total / max(state.total_attempts, 1))}%")
    print()

    tips = [
        "Try 'find -exec' for running commands on each found file without xargs.",
        "Use 'find -print0 | xargs -0' for filenames with spaces.",
        "GNU parallel is like xargs on steroids -- great for CPU-heavy tasks.",
        "Combine 'cut' and 'paste' to rearrange columns in data files.",
        "Use 'sort -t: -k3 -n /etc/passwd' to sort users by UID.",
        "The 'column -t' command can align columnar data beautifully.",
        "Use 'comm' to compare two sorted files (like set operations).",
        "Try 'tr -dc' to keep only specific characters (delete complement).",
    ]
    print(colored(f"  Pro tip: {random.choice(tips)}", C.CYAN))
    print()


# ---- Lesson Runner -----------------------------------------------------------

def run_lesson(state):
    lesson = LESSONS[state.current_lesson]

    show_lesson(state)

    attempts = 0
    while True:
        print(f"  Type {colored('hint', C.YELLOW)} for a hint, {colored('show', C.YELLOW)} to see the answer, {colored('skip', C.YELLOW)} to skip, or {colored('menu', C.YELLOW)} to go back.\n")

        try:
            cmd = input(colored("  $ ", C.GREEN, C.BOLD)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return "menu"

        if not cmd:
            continue

        if cmd == "menu":
            return "menu"

        if cmd == "skip":
            print(colored("\n  Skipping...", C.YELLOW))
            state.current_lesson = min(state.current_lesson + 1, len(LESSONS) - 1)
            return "next"

        if cmd == "hint":
            state.hints_used += 1
            print(f"\n  {colored('HINT:', C.YELLOW, C.BOLD)} {colored(lesson['hint'], C.YELLOW)}\n")
            continue

        if cmd == "show":
            state.hints_used += 1
            print(f"\n  {colored('ANSWER:', C.YELLOW, C.BOLD)} {colored(lesson['answer'], C.GREEN)}\n")
            continue

        if cmd.startswith("peek "):
            fname = cmd[5:].strip()
            filepath = os.path.join(state.sandbox_dir, fname)
            if os.path.exists(filepath):
                print_file_preview(filepath, max_lines=30)
            else:
                print(colored(f"  File not found: {fname}", C.RED))
            continue

        if cmd == "tree":
            print()
            print_directory_tree(state.sandbox_dir, max_depth=3)
            print()
            continue

        # Execute the command
        output, error = run_command(cmd, state.sandbox_dir)
        state.total_attempts += 1
        attempts += 1

        if error:
            print(colored(f"\n  {error}\n", C.RED))
            continue

        # Show output
        if output:
            print(colored("\n  Output:", C.BOLD))
            hr(".")
            out_lines = output.rstrip().split("\n")
            for line in out_lines[:30]:
                print(f"    {line}")
            if len(out_lines) > 30:
                print(colored(f"    ... ({len(out_lines) - 30} more lines)", C.DIM))
            hr(".")
        else:
            print(colored("\n  (no output)\n", C.DIM))
            # Still check -- some commands produce no output and that might be expected
            # but for most lessons we expect output, so continue
            try:
                if lesson["check"]("", cmd):
                    pass  # fall through to success
                else:
                    continue
            except Exception:
                continue

        # Check if correct
        try:
            if lesson["check"](output if output else "", cmd):
                points = max(10 - (attempts - 1) * 2, 2)
                state.score += points
                state.lessons_passed.append(state.current_lesson)

                print()
                print(colored(f"  CORRECT! +{points} points", C.GREEN, C.BOLD))

                if attempts == 1:
                    print(colored("  First try! Perfect!", C.GREEN))
                elif attempts <= 3:
                    print(colored("  Nice work!", C.GREEN))

                # Show canonical answer if different
                if cmd.strip() != lesson["answer"]:
                    print(colored(f"\n  Reference solution: {lesson['answer']}", C.DIM))

                print()
                input(colored("  Press Enter to continue...", C.DIM))

                state.current_lesson += 1
                return "next"
            else:
                print(colored("\n  Not quite right. The output doesn't fully match the task.", C.YELLOW))
                print(colored("  Read the task carefully and try again. Type 'hint' if stuck.\n", C.DIM))
        except Exception:
            print(colored("\n  Hmm, couldn't verify. Try a different approach.\n", C.YELLOW))


# ---- Main Loop ---------------------------------------------------------------

def main():
    state = TutorState()
    sandbox = state.create_sandbox()

    try:
        while True:
            show_main_menu(state)

            try:
                choice = input(colored("  > ", C.WHITE, C.BOLD)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if choice in ("q", "quit", "exit"):
                break

            elif choice in ("s", "start", ""):
                if state.current_lesson >= len(LESSONS):
                    show_completion(state)
                    input(colored("\n  Press Enter to return to menu...", C.DIM))
                    continue

                while state.current_lesson < len(LESSONS):
                    result = run_lesson(state)
                    if result == "menu":
                        break

                if state.current_lesson >= len(LESSONS):
                    show_completion(state)
                    input(colored("\n  Press Enter to return to menu...", C.DIM))

            elif choice.startswith(("j ", "jump ")):
                parts = choice.split()
                if len(parts) >= 2 and parts[-1].isdigit():
                    n = int(parts[-1]) - 1
                    if 0 <= n < len(LESSONS):
                        state.current_lesson = n
                        result = run_lesson(state)
                    else:
                        print(colored(f"  Lesson {n + 1} not found (1-{len(LESSONS)})", C.RED))
                        input(colored("  Press Enter...", C.DIM))

            elif choice in ("f", "free"):
                free_mode(state)

            else:
                print(colored("  Unknown command. Try: s, j N, f, or q", C.RED))
                input(colored("  Press Enter...", C.DIM))

    finally:
        state.cleanup()
        print(colored("\n  Thanks for learning pipeline tools! Happy piping.\n", C.CYAN))


if __name__ == "__main__":
    main()
