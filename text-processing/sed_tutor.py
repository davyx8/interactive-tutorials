#!/usr/bin/env python3
"""
sed-tutor: An interactive CLI app that teaches you sed from basics to advanced.
No dependencies required — just Python 3.6+.
"""

import subprocess
import tempfile
import os
import sys
import shutil
import textwrap
import re

# ─── Colors ───────────────────────────────────────────────────────────────────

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
   ╔══════════════════════════════════════════════════╗
   ║                                                  ║
   ║         ___  ___  __| |  | |_ _   _| |_ ___  _ __║
   ║        / __|/ _ \/ _` |  | __| | | | __/ _ \| '__|║
   ║        \__ \  __/ (_| |  | |_| |_| | || (_) | |  ║
   ║        |___/\___|\__,_|   \__|\__,_|\__\___/|_|  ║
   ║                                                   ║
   ║        Interactive Sed Tutorial                   ║
   ╚══════════════════════════════════════════════════╝
"""
    print(colored(art, C.CYAN, C.BOLD))

# ─── Sandbox file system ──────────────────────────────────────────────────────

SAMPLE_FILES = {
    "config.ini": textwrap.dedent("""\
        [server]
        host = 127.0.0.1
        port = 8080
        debug = true
        max_connections = 100

        [database]
        host = db.example.com
        port = 5432
        name = production_db
        user = admin
        password = s3cret_pass

        [cache]
        enabled = true
        ttl = 3600
        backend = redis
        host = cache.example.com
        port = 6379

        [logging]
        level = DEBUG
        file = /var/log/app.log
        max_size = 50MB
        rotate = daily
    """),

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
        id,name,department,salary,city
        1,Alice Johnson,Engineering,95000,New York
        2,Bob Smith,Marketing,72000,Chicago
        3,Charlie Brown,Engineering,88000,San Francisco
        4,Diana Prince,Sales,67000,New York
        5,Eve Torres,Marketing,71000,Chicago
        6,Frank Castle,Engineering,102000,San Francisco
        7,Grace Hopper,Engineering,115000,New York
        8,Hank Pym,Sales,69000,Chicago
        9,Ivy Chen,Marketing,74000,San Francisco
        10,Jack Ryan,Sales,78000,New York
    """),

    "webpage.html": textwrap.dedent("""\
        <html>
        <head>
            <title>Welcome to My Site</title>
            <meta charset="utf-8">
        </head>
        <body>
            <h1>Hello World</h1>
            <p>This is a <b>sample</b> paragraph with <i>formatting</i>.</p>
            <p>Visit <a href="https://example.com">our website</a> for more info.</p>
            <ul>
                <li>Item one</li>
                <li>Item two</li>
                <li>Item three</li>
            </ul>
            <div class="footer">
                <p>Copyright 2024 &copy; Example Corp</p>
            </div>
        </body>
        </html>
    """),

    "script.sh": textwrap.dedent("""\
        #!/bin/bash
        # Deploy script for production server
        # Author: devops team
        # Last updated: 2024-01-15

        APP_DIR="/opt/myapp"
        LOG_FILE="/var/log/deploy.log"
        #BACKUP_DIR="/opt/backups"
        PORT=8080
        # DEBUG_MODE=true
        ENVIRONMENT="production"

        echo "Starting deployment..."
        # echo "Debug: checking prerequisites"

        # Stop the old service
        #systemctl stop myapp
        systemctl stop myapp.service

        # Deploy new version
        cp -r build/* $APP_DIR/
        chown -R app:app $APP_DIR

        # Start the service
        systemctl start myapp.service
        echo "Deployment complete on port $PORT"

        # Uncomment below for verbose logging
        #tail -f $LOG_FILE
    """),

    "poem.txt": textwrap.dedent("""\
        The fog comes
        on little cat feet.
        It sits looking
        over harbor and city
        on silent haunches
        and then moves on.
        -- Carl Sandburg

        Do not go gentle into that good night,
        Old age should burn and rave at close of day;
        Rage, rage against the dying of the light.
        -- Dylan Thomas

        Two roads diverged in a yellow wood,
        And sorry I could not travel both
        And be one traveler, long I stood
        And looked down one as far as I could
        To where it bent in the undergrowth;
        -- Robert Frost

        I wandered lonely as a cloud
        That floats on high o'er vales and hills,
        When all at once I saw a crowd,
        A host, of golden daffodils;
        -- William Wordsworth
    """),

    "hosts.txt": textwrap.dedent("""\
        127.0.0.1    localhost
        127.0.1.1    devbox

        # Production servers
        192.168.1.10    web-server-01
        192.168.1.11    web-server-02
        192.168.1.12    web-server-03

        # Database servers
        192.168.2.10    db-primary
        192.168.2.11    db-replica-01
        192.168.2.12    db-replica-02

        # Cache servers
        192.168.3.10    redis-01
        192.168.3.11    redis-02

        # Staging (disabled)
        #10.0.0.50    staging-web
        #10.0.0.51    staging-db
        #10.0.0.52    staging-cache
    """),

    "json_ugly.txt": textwrap.dedent("""\
        {"name":"Alice","age":30,"city":"New York","email":"alice@example.com"}
        {"name":"Bob","age":25,"city":"Chicago","email":"bob@test.com"}
        {"name":"Charlie","age":35,"city":"San Francisco","email":"charlie@example.com"}
        {"name":"Diana","age":28,"city":"New York","email":"diana@wonder.org"}
        {"name":"Eve","age":32,"city":"Chicago","email":"eve@example.com"}
    """),
}


# ─── Precomputed strings (backslashes not allowed in f-string exprs <3.12) ──

_BACKREF_ONE = colored("\\1", C.YELLOW)
_BACKREF_TWO = colored("\\2", C.YELLOW)
_AMPERSAND = colored("&", C.YELLOW, C.BOLD)
_HOLD_SPACE = colored("hold space", C.MAGENTA, C.BOLD)
_PATTERN_SPACE = colored("pattern space", C.GREEN, C.BOLD)
_CAPTURE_GROUP = colored("\\(..\\)", C.YELLOW)
_FIRST_STEP = colored("first~step", C.YELLOW)

# Insert/Append/Change syntax examples (backslash-heavy)
_INSERT_SYNTAX = colored("'ADDRESS i\\\\TEXT'", C.GREEN)
_INSERT_EX1 = colored("1i\\\\HEADER", C.GREEN)
_INSERT_EX2 = colored("/pattern/i\\\\new line", C.GREEN)
_APPEND_SYNTAX = colored("'ADDRESS a\\\\TEXT'", C.GREEN)
_APPEND_EX1 = colored("$a\\\\END", C.GREEN)
_APPEND_EX2 = colored("/pattern/a\\\\new line", C.GREEN)
_CHANGE_SYNTAX = colored("'ADDRESS c\\\\NEW TEXT'", C.GREEN)
_CHANGE_EX1 = colored("3c\\\\replaced", C.GREEN)
_CHANGE_EX2 = colored("/old/c\\\\new content", C.GREEN)

# Capture group syntax examples
_SUBST_CAPTURE_SYNTAX = colored("'s/\\\\(PATTERN\\\\)/\\\\1/'", C.GREEN)
_ESCAPED_GROUP = colored("\\\\(group\\\\)", C.GREEN)
_BACKREF_ONE_YELLOW = colored("\\\\1", C.YELLOW)
_BACKREF_TWO_YELLOW = colored("\\\\2", C.YELLOW)

# Substitution examples with backslash refs
_SWAP_EXAMPLE = "sed 's/\\(.*\\)=\\(.*\\)/\\2=\\1/' swaps sides of ="
_NEWLINE_ESCAPE = colored("\\n", C.YELLOW)

# ─── Lessons ──────────────────────────────────────────────────────────────────

LESSONS = [
    # ── Module 1: First Steps ──
    {
        "module": "First Steps",
        "title": "Print Lines with p",
        "explanation": f"""
{colored("sed", C.YELLOW, C.BOLD)} is a {colored("s", C.BOLD)}tream {colored("ed", C.BOLD)}itor — it transforms text line by line.

By default, sed prints every line. The {colored("p", C.YELLOW, C.BOLD)} command prints a line
explicitly. Combined with {colored("-n", C.CYAN)} (suppress default output), it acts
like a filter.

{colored("Syntax:", C.BOLD)}  sed {colored("-n", C.CYAN)} {colored("'p'", C.GREEN)} {colored("FILE", C.CYAN)}

  {colored("-n", C.YELLOW)}   suppress automatic printing
  {colored("p", C.YELLOW)}    print the current line
""",
        "file": "poem.txt",
        "task": "Print only lines 1 through 4 of poem.txt using sed (use -n with line range and p)",
        "hint": "sed -n '1,4p' poem.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "-n" in cmd and "p" in cmd and "fog" in out and "feet" in out and out.strip().count("\n") == 3,
        "answer": "sed -n '1,4p' poem.txt",
    },
    {
        "module": "First Steps",
        "title": "Quit Early with q",
        "explanation": f"""
The {colored("q", C.YELLOW, C.BOLD)} command tells sed to {colored("quit", C.BOLD)} after processing a line.
Useful for reading just the beginning of huge files (like head).

{colored("Syntax:", C.BOLD)}  sed {colored("'Nq'", C.GREEN)} {colored("FILE", C.CYAN)}

  {colored("5q", C.GREEN)}   print lines 1-5, then quit
  {colored("1q", C.GREEN)}   print just line 1, then quit
""",
        "file": "server.log",
        "task": "Print only the first 3 lines of server.log using sed's q command",
        "hint": "sed '3q' server.log",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "q" in cmd and "Server started" in out and out.strip().count("\n") == 2,
        "answer": "sed '3q' server.log",
    },
    {
        "module": "First Steps",
        "title": "Line Addressing with d and p",
        "explanation": f"""
You can target specific lines by number:

  {colored("Nd", C.YELLOW)}    delete line N
  {colored("Np", C.YELLOW)}    print line N (use with -n)

Or combine with {colored("-n", C.CYAN)} to print a specific line:
  sed -n {colored("'5p'", C.GREEN)} file    — print only line 5

Or delete a specific line:
  sed {colored("'3d'", C.GREEN)} file       — print everything except line 3
""",
        "file": "data.csv",
        "task": "Print the data.csv file but delete the header line (line 1) using sed's d command",
        "hint": "sed '1d' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "1d" in cmd.replace(" ", "") and "id,name" not in out and "Alice" in out,
        "answer": "sed '1d' data.csv",
    },

    # ── Module 2: Substitution Basics ──
    {
        "module": "Substitution Basics",
        "title": "Simple Substitution: s/old/new/",
        "explanation": f"""
The {colored("s", C.YELLOW, C.BOLD)} command is the heart of sed — {colored("substitution", C.BOLD)}.

{colored("Syntax:", C.BOLD)}  sed {colored("'s/PATTERN/REPLACEMENT/'", C.GREEN)} {colored("FILE", C.CYAN)}

By default it replaces only the {colored("first", C.BOLD)} occurrence on each line.

Example: sed 's/cat/dog/' file.txt
  Changes "the cat sat on the cat mat" to "the dog sat on the cat mat"
""",
        "file": "poem.txt",
        "task": "Replace 'cloud' with 'star' in poem.txt",
        "hint": "sed 's/cloud/star/' poem.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "s/" in cmd and "star" in out and "cloud" not in out,
        "answer": "sed 's/cloud/star/' poem.txt",
    },
    {
        "module": "Substitution Basics",
        "title": "Global Flag: g",
        "explanation": f"""
Without the {colored("g", C.YELLOW, C.BOLD)} flag, sed only replaces the {colored("first", C.BOLD)} match per line.
Add {colored("g", C.YELLOW, C.BOLD)} to replace {colored("ALL", C.RED, C.BOLD)} occurrences on each line.

{colored("Syntax:", C.BOLD)}  sed {colored("'s/PATTERN/REPLACEMENT/g'", C.GREEN)} {colored("FILE", C.CYAN)}

Example: sed 's/the/THE/g' file
  Changes every 'the' on every line, not just the first one.
""",
        "file": "poem.txt",
        "task": "Replace ALL occurrences of 'on' with 'upon' in poem.txt (use the g flag)",
        "hint": "sed 's/on/upon/g' poem.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "/g" in cmd and "upon" in out,
        "answer": "sed 's/on/upon/g' poem.txt",
    },
    {
        "module": "Substitution Basics",
        "title": "Case-Insensitive Flag: I",
        "explanation": f"""
The {colored("I", C.YELLOW, C.BOLD)} flag (capital i) makes the match case-insensitive.
Can combine with g: {colored("s/pattern/replace/gI", C.GREEN)}

{colored("Syntax:", C.BOLD)}  sed {colored("'s/PATTERN/REPLACEMENT/I'", C.GREEN)} {colored("FILE", C.CYAN)}

Example: sed 's/error/PROBLEM/gI' log
  Matches 'error', 'Error', 'ERROR', etc.
""",
        "file": "server.log",
        "task": "Replace all occurrences of 'info' (case-insensitive) with 'NOTICE' in server.log",
        "hint": "sed 's/info/NOTICE/gI' server.log",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "I" in cmd and "NOTICE" in out and "INFO" not in out,
        "answer": "sed 's/info/NOTICE/gI' server.log",
    },
    {
        "module": "Substitution Basics",
        "title": "Replace Nth Occurrence",
        "explanation": f"""
You can replace only the {colored("Nth", C.BOLD)} occurrence on a line by putting
a number instead of (or before) g:

  {colored("s/pat/rep/2", C.GREEN)}    replace the 2nd occurrence
  {colored("s/pat/rep/3", C.GREEN)}    replace the 3rd occurrence
  {colored("s/pat/rep/2g", C.GREEN)}   replace from the 2nd occurrence onward

This is very handy for structured data like CSV.
""",
        "file": "json_ugly.txt",
        "task": "In json_ugly.txt, replace only the 2nd occurrence of a comma on each line with ' | ' (pipe with spaces)",
        "hint": "sed 's/,/ | /2' json_ugly.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "/2" in cmd and " | " in out,
        "answer": "sed 's/,/ | /2' json_ugly.txt",
    },

    # ── Module 3: Addresses & Ranges ──
    {
        "module": "Addresses & Ranges",
        "title": "Line Number Addresses",
        "explanation": f"""
Every sed command can be preceded by an {colored("address", C.BOLD)} that limits
which lines it applies to:

  {colored("3s/a/b/", C.GREEN)}       substitute only on line 3
  {colored("5d", C.GREEN)}            delete line 5
  {colored("$d", C.GREEN)}            delete the {colored("last", C.BOLD)} line ($ = last)

{colored("$", C.YELLOW, C.BOLD)} is a special address meaning "the last line".
""",
        "file": "data.csv",
        "task": "Delete the last line of data.csv using the $ address",
        "hint": "sed '$d' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "$" in cmd and "d" in cmd and "Jack" not in out and "Alice" in out,
        "answer": "sed '$d' data.csv",
    },
    {
        "module": "Addresses & Ranges",
        "title": "Regex Addresses: /pattern/",
        "explanation": f"""
Instead of line numbers, you can use {colored("regex", C.BOLD)} to match lines:

  {colored("/ERROR/d", C.GREEN)}          delete lines matching ERROR
  {colored("/^#/d", C.GREEN)}             delete comment lines
  {colored("/pattern/s/a/b/", C.GREEN)}   substitute only on matching lines

The regex is enclosed in {colored("/slashes/", C.YELLOW)}.
""",
        "file": "hosts.txt",
        "task": "Delete all comment lines (lines starting with #) from hosts.txt",
        "hint": "sed '/^#/d' hosts.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "/^#" in cmd and "d" in cmd and "#" not in out and "localhost" in out,
        "answer": "sed '/^#/d' hosts.txt",
    },
    {
        "module": "Addresses & Ranges",
        "title": "Line Ranges: N,M",
        "explanation": f"""
A range applies a command to lines {colored("N through M", C.BOLD)}:

  {colored("2,5d", C.GREEN)}           delete lines 2 through 5
  {colored("3,7s/a/b/g", C.GREEN)}     substitute only on lines 3-7
  {colored("1,/pattern/d", C.GREEN)}    delete from line 1 to first match

Mix line numbers and regex:
  {colored("/start/,/end/d", C.GREEN)}   delete from 'start' to 'end'
""",
        "file": "config.ini",
        "task": "Print only the [database] section of config.ini (lines from [database] to the next empty line). Use -n with a range and p.",
        "hint": "sed -n '/\\[database\\]/,/^$/p' config.ini",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "-n" in cmd and "p" in cmd and "database" in out and "production_db" in out,
        "answer": "sed -n '/\\[database\\]/,/^$/p' config.ini",
    },
    {
        "module": "Addresses & Ranges",
        "title": "Step Addressing: first~step",
        "explanation": f"""
GNU sed supports {_FIRST_STEP} addressing:

  {colored("1~2", C.GREEN)}    every odd line (start at 1, step 2)
  {colored("2~2", C.GREEN)}    every even line (start at 2, step 2)
  {colored("0~3", C.GREEN)}    every 3rd line (lines 3, 6, 9...)
  {colored("1~3", C.GREEN)}    lines 1, 4, 7, 10...

Combine with any command: {colored("1~2d", C.GREEN)} deletes odd lines.
""",
        "file": "data.csv",
        "task": "Print only every other line of data.csv starting from line 1 (odd lines: 1, 3, 5...) using -n and step addressing",
        "hint": "sed -n '1~2p' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "-n" in cmd and "~2" in cmd and "id,name" in out and "Alice" not in out and "Bob" in out,
        "answer": "sed -n '1~2p' data.csv",
    },

    # ── Module 4: Delete & Insert ──
    {
        "module": "Delete & Insert",
        "title": "Delete Lines: d",
        "explanation": f"""
The {colored("d", C.YELLOW, C.BOLD)} command deletes lines from the output.

  {colored("sed '/pattern/d'", C.GREEN)}      delete matching lines
  {colored("sed '3,5d'", C.GREEN)}            delete lines 3-5
  {colored("sed '/^$/d'", C.GREEN)}           delete empty lines

Remember: sed does NOT modify the original file by default.
It outputs the modified text to stdout.
""",
        "file": "hosts.txt",
        "task": "Remove all empty lines AND all comment lines from hosts.txt (use two -e expressions or semicolons)",
        "hint": "sed '/^$/d;/^#/d' hosts.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "d" in cmd and "#" not in out and "localhost" in out and "\n\n" not in out.strip(),
        "answer": "sed '/^$/d;/^#/d' hosts.txt",
    },
    {
        "module": "Delete & Insert",
        "title": "Insert Before: i",
        "explanation": f"""
The {colored("i", C.YELLOW, C.BOLD)} command inserts text {colored("before", C.BOLD)} the matched line.

{colored("Syntax:", C.BOLD)}  sed {_INSERT_SYNTAX} file

  {_INSERT_EX1}            insert HEADER before line 1
  {_INSERT_EX2}   insert before matched lines

In modern GNU sed you can use: sed 'Ni text' (without backslash).
""",
        "file": "data.csv",
        "task": "Insert a comment line '# Employee Data Export' before line 1 of data.csv",
        "hint": "sed '1i\\# Employee Data Export' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "i" in cmd and "Employee" in out and out.strip().startswith("#"),
        "answer": "sed '1i\\# Employee Data Export' data.csv",
    },
    {
        "module": "Delete & Insert",
        "title": "Append After: a",
        "explanation": f"""
The {colored("a", C.YELLOW, C.BOLD)} command appends text {colored("after", C.BOLD)} the matched line.

{colored("Syntax:", C.BOLD)}  sed {_APPEND_SYNTAX} file

  {_APPEND_EX1}               append END after last line
  {_APPEND_EX2}   append after matched lines

Very useful for adding entries to config files.
""",
        "file": "hosts.txt",
        "task": "Append the line '192.168.1.13    web-server-04' after the line containing 'web-server-03'",
        "hint": "sed '/web-server-03/a\\192.168.1.13    web-server-04' hosts.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "a" in cmd and "web-server-04" in out and "web-server-03" in out,
        "answer": "sed '/web-server-03/a\\192.168.1.13    web-server-04' hosts.txt",
    },
    {
        "module": "Delete & Insert",
        "title": "Change Entire Line: c",
        "explanation": f"""
The {colored("c", C.YELLOW, C.BOLD)} command {colored("replaces the entire line", C.BOLD)} with new text.

{colored("Syntax:", C.BOLD)}  sed {_CHANGE_SYNTAX} file

  {_CHANGE_EX1}            replace line 3 entirely
  {_CHANGE_EX2}      replace matching lines

Unlike s//, which replaces part of a line, c replaces the whole line.
""",
        "file": "config.ini",
        "task": "Change the line containing 'debug = true' to 'debug = false' using the c command",
        "hint": "sed '/debug = true/c\\debug = false' config.ini",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and ("c\\" in cmd or "c " in cmd) and "debug = false" in out and "debug = true" not in out,
        "answer": "sed '/debug = true/c\\debug = false' config.ini",
    },

    # ── Module 5: Advanced Substitution ──
    {
        "module": "Advanced Substitution",
        "title": "The & (Matched String)",
        "explanation": f"""
In the replacement part of s///, {_AMPERSAND} represents the
{colored("entire matched text", C.BOLD)}.

{colored("Syntax:", C.BOLD)}  sed {colored("'s/PATTERN/(&)/'", C.GREEN)} file

Examples:
  {colored("s/[0-9]+/[&]/g", C.GREEN)}    wrap every number in brackets
  {colored("s/ERROR/***&***/g", C.GREEN)}  highlight ERROR -> ***ERROR***

Very powerful for wrapping or decorating matches without retyping them.
""",
        "file": "server.log",
        "task": "Wrap every occurrence of 'ERROR' in server.log with square brackets, making it '[ERROR]' (use & in the replacement)",
        "hint": "sed 's/ERROR/[&]/g' server.log",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "&" in cmd and "[ERROR]" in out,
        "answer": "sed 's/ERROR/[&]/g' server.log",
    },
    {
        "module": "Advanced Substitution",
        "title": "Capture Groups and Backreferences",
        "explanation": f"""
Use {_CAPTURE_GROUP} to capture groups and {_BACKREF_ONE} to reference them.

{colored("Syntax:", C.BOLD)}  sed {_SUBST_CAPTURE_SYNTAX} file

In sed's basic regex (BRE), parentheses must be escaped:
  {_ESCAPED_GROUP}   — captures text into group 1

In the replacement, reference with {_BACKREF_ONE_YELLOW}, {_BACKREF_TWO_YELLOW}, etc.

Example: {_SWAP_EXAMPLE}
""",
        "file": "data.csv",
        "task": "Rearrange data.csv lines (except the header) to show 'name (department)' format. Use sed to capture the name and department fields. Apply only to lines 2 onward: extract field 2 (name) and field 3 (dept) and print as 'name (department)'.",
        "hint": "sed -n '2,$s/[^,]*,\\([^,]*\\),\\([^,]*\\),.*/\\1 (\\2)/p' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "\\1" in cmd and "Alice" in out and ("Engineering" in out or "Marketing" in out),
        "answer": "sed -n '2,$s/[^,]*,\\([^,]*\\),\\([^,]*\\),.*/\\1 (\\2)/p' data.csv",
    },
    {
        "module": "Advanced Substitution",
        "title": "Multi-Flag Combos and Alternate Delimiters",
        "explanation": f"""
You can combine flags: {colored("s/pat/rep/gI", C.GREEN)} (global + case-insensitive).

And use {colored("alternate delimiters", C.BOLD)} when patterns contain slashes:

  {colored("s|/var/log|/tmp/log|g", C.GREEN)}     use | as delimiter
  {colored("s#http://#https://#g", C.GREEN)}       use # as delimiter

Any character after 's' becomes the delimiter. Avoids leaning
toothpick syndrome with paths and URLs.
""",
        "file": "config.ini",
        "task": "Replace the path '/var/log/app.log' with '/tmp/app.log' in config.ini (use an alternate delimiter to avoid escaping slashes)",
        "hint": "sed 's|/var/log/app.log|/tmp/app.log|' config.ini",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "/tmp/app.log" in out and "/var/log/app.log" not in out and ("s|" in cmd or "s#" in cmd or "s%" in cmd),
        "answer": "sed 's|/var/log/app.log|/tmp/app.log|' config.ini",
    },

    # ── Module 6: Hold Space & Multi-line ──
    {
        "module": "Hold Space & Multi-line",
        "title": "Joining Lines with N",
        "explanation": f"""
sed has two buffers: the {_PATTERN_SPACE} (current line) and
the {_HOLD_SPACE} (auxiliary storage).

{colored("N", C.YELLOW, C.BOLD)} appends the {colored("next", C.BOLD)} line to the pattern space (separated
by a newline). This lets you work with multiple lines at once.

Example: sed 'N;s/\\n/ /' file
  Joins every pair of lines with a space.
""",
        "file": "poem.txt",
        "task": "Join every pair of consecutive lines in poem.txt with a space (use N then substitute the newline). Hint: use 'N;s/\\n/ /'.",
        "hint": "sed 'N;s/\\n/ /' poem.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "N" in cmd and "\\n" in cmd and "fog comes on" in out,
        "answer": "sed 'N;s/\\n/ /' poem.txt",
    },
    {
        "module": "Hold Space & Multi-line",
        "title": "Hold and Get: h, H, g, G, x",
        "explanation": f"""
The {_HOLD_SPACE} commands:

  {colored("h", C.YELLOW)}  copy pattern space to hold space (overwrite)
  {colored("H", C.YELLOW)}  append pattern space to hold space
  {colored("g", C.YELLOW)}  copy hold space to pattern space (overwrite)
  {colored("G", C.YELLOW)}  append hold space to pattern space
  {colored("x", C.YELLOW)}  exchange pattern and hold spaces

Classic use: reverse line order.
  sed -n '1!G;h;$p' file  — reverses all lines!

Let's try something simpler: duplicate the first line at the end.
""",
        "file": "data.csv",
        "task": "Reverse the line order of data.csv using sed (use the classic: sed -n '1!G;h;$p')",
        "hint": "sed -n '1!G;h;$p' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "G" in cmd and "h" in cmd and out.strip().splitlines()[0].startswith("10,Jack") and "id,name" in out.strip().splitlines()[-1],
        "answer": "sed -n '1!G;h;$p' data.csv",
    },

    # ── Module 7: Real-World Challenges ──
    {
        "module": "Real-World Challenges",
        "title": "Config File Editing",
        "explanation": f"""
{colored("Challenge time!", C.MAGENTA, C.BOLD)} Real sysadmins use sed to edit config files.

Typical tasks:
  - Change a setting value
  - Comment/uncomment lines
  - Add entries after a section marker

Let's update a production config.
""",
        "file": "config.ini",
        "task": "Change the port from 8080 to 9090 in config.ini (be specific — match 'port = 8080')",
        "hint": "sed 's/port = 8080/port = 9090/' config.ini",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "9090" in out and "port" in cmd and out.count("port") >= 2,
        "answer": "sed 's/port = 8080/port = 9090/' config.ini",
    },
    {
        "module": "Real-World Challenges",
        "title": "Log Cleanup",
        "explanation": f"""
{colored("Log processing", C.MAGENTA, C.BOLD)} is one of sed's bread-and-butter use cases.

Strip timestamps, filter severity levels, reformat entries —
all in a single pipeline.
""",
        "file": "server.log",
        "task": "Remove the date-time prefix (the 'YYYY-MM-DD HH:MM:SS ' part) from every line in server.log",
        "hint": "sed 's/^[0-9-]* [0-9:]* //' server.log",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "s/" in cmd and "2024" not in out and "INFO" in out and "ERROR" in out,
        "answer": "sed 's/^[0-9-]* [0-9:]* //' server.log",
    },
    {
        "module": "Real-World Challenges",
        "title": "CSV Transformation",
        "explanation": f"""
{colored("CSV wrangling", C.MAGENTA, C.BOLD)} with sed: change delimiters, reformat fields,
filter rows — all without loading into a spreadsheet.

A common task: convert CSV to a different format.
""",
        "file": "data.csv",
        "task": "Convert data.csv from comma-separated to tab-separated (replace all commas with tabs). Use the g flag.",
        "hint": "sed 's/,/\\t/g' data.csv",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "/g" in cmd and "\\t" in cmd and "\t" in out and "," not in out,
        "answer": "sed 's/,/\\t/g' data.csv",
    },
    {
        "module": "Real-World Challenges",
        "title": "Stripping HTML Tags",
        "explanation": f"""
{colored("Stripping HTML", C.MAGENTA, C.BOLD)} is a classic sed exercise. While not a proper
HTML parser, sed handles simple tag removal well.

The key pattern: {colored("s/<[^>]*>//g", C.GREEN)}
This matches < followed by anything except >, then >.
""",
        "file": "webpage.html",
        "task": "Remove all HTML tags from webpage.html (strip anything between < and >), then also remove empty lines. Pipe to sed '/^$/d' or use two expressions.",
        "hint": "sed 's/<[^>]*>//g;/^$/d' webpage.html",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "<" not in out and ">" not in out and "Hello World" in out,
        "answer": "sed 's/<[^>]*>//g;/^$/d' webpage.html",
    },
    {
        "module": "Real-World Challenges",
        "title": "Commenting and Uncommenting Lines",
        "explanation": f"""
{colored("Toggle comments", C.MAGENTA, C.BOLD)} in config files and scripts is a
very common admin task.

To comment out:   {colored("s/^/# /", C.GREEN)}  or  {colored("s/^/#/", C.GREEN)}
To uncomment:     {colored("s/^#//" , C.GREEN)}   or  {colored("s/^# //", C.GREEN)}

Apply to specific lines with addresses for surgical precision.
""",
        "file": "script.sh",
        "task": "Uncomment all commented-out lines in script.sh (remove the leading # from lines that start with #, but keep lines starting with #! intact). Hint: target lines starting with # followed by a non-! character.",
        "hint": "sed 's/^#\\([^!]\\)/\\1/' script.sh",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "s/" in cmd and "#!/bin/bash" in out and "BACKUP_DIR" in out and out.count("#!") <= 1 and "systemctl stop myapp\n" in out,
        "answer": "sed 's/^#\\([^!]\\)/\\1/' script.sh",
    },
    {
        "module": "Real-World Challenges",
        "title": "Bulk Renaming Patterns",
        "explanation": f"""
{colored("Bulk transformations", C.MAGENTA, C.BOLD)} on structured data. Imagine generating
rename commands, SQL statements, or config blocks from a list.

sed can transform each line into a command or new format using
capture groups and backreferences.
""",
        "file": "hosts.txt",
        "task": "Transform hostnames in hosts.txt: for lines containing 'web-server', change 'web-server' to 'nginx' (e.g., web-server-01 becomes nginx-01). Only substitute 'web-server' with 'nginx'.",
        "hint": "sed 's/web-server/nginx/g' hosts.txt",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "nginx" in out and "web-server" not in out and "nginx-01" in out,
        "answer": "sed 's/web-server/nginx/g' hosts.txt",
    },
    {
        "module": "Real-World Challenges",
        "title": "Pipeline Power: sed + sort + uniq",
        "explanation": f"""
{colored("Final boss!", C.RED, C.BOLD)} sed shines in pipelines with other Unix tools.

  sed ... | {colored("sort", C.YELLOW)}           sort results
  sed ... | {colored("sort | uniq -c", C.YELLOW)}  count unique values
  sed ... | {colored("wc -l", C.YELLOW)}           count lines
  sed ... | {colored("head -5", C.YELLOW)}          first 5 results

Combine sed's transformation power with sorting and counting!
""",
        "file": "data.csv",
        "task": "Extract just the department names from data.csv (skip the header, pull the 3rd field), sort them, and count unique occurrences. Pipe sed through sort and uniq -c.",
        "hint": "sed -n '2,$s/[^,]*,[^,]*,\\([^,]*\\),.*/\\1/p' data.csv | sort | uniq -c",
        "check": lambda out, cmd: cmd.strip().startswith("sed") and "|" in cmd and "sort" in cmd and "uniq" in cmd and "Engineering" in out and "Marketing" in out,
        "answer": "sed -n '2,$s/[^,]*,[^,]*,\\([^,]*\\),.*/\\1/p' data.csv | sort | uniq -c",
    },
]


# ─── State ────────────────────────────────────────────────────────────────────

class TutorState:
    def __init__(self):
        self.current_lesson = 0
        self.score = 0
        self.total_attempts = 0
        self.hints_used = 0
        self.lessons_passed = []
        self.sandbox_dir = None

    def create_sandbox(self):
        self.sandbox_dir = tempfile.mkdtemp(prefix="sed_tutor_")
        for name, content in SAMPLE_FILES.items():
            path = os.path.join(self.sandbox_dir, name)
            with open(path, "w") as f:
                f.write(content)
        return self.sandbox_dir

    def cleanup(self):
        if self.sandbox_dir and os.path.exists(self.sandbox_dir):
            shutil.rmtree(self.sandbox_dir)


# ─── UI Helpers ───────────────────────────────────────────────────────────────

def clear_screen():
    os.system("clear" if os.name != "nt" else "cls")

def term_width():
    return shutil.get_terminal_size((80, 24)).columns

def hr(char="─", color=C.DIM):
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
    bar = colored("█" * filled, C.GREEN) + colored("░" * (width - filled), C.DIM)
    pct = int(100 * current / total) if total > 0 else 0
    return f"[{bar}] {pct}% ({current}/{total})"

def print_file_preview(filepath, max_lines=12):
    """Show a preview of the file content."""
    try:
        with open(filepath, "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return

    print(colored(f"\n  File: {os.path.basename(filepath)}", C.CYAN, C.BOLD))
    hr("·")
    for i, line in enumerate(lines[:max_lines], 1):
        num = colored(f"  {i:>3} ", C.DIM)
        print(f"{num}{colored('│', C.DIM)} {line.rstrip()}")
    if len(lines) > max_lines:
        print(colored(f"       ... ({len(lines) - max_lines} more lines)", C.DIM))
    hr("·")

def run_sed_command(cmd, cwd):
    """Execute a sed command safely in the sandbox."""
    stripped = cmd.strip()

    # Allow sed commands, potentially piped to safe commands
    safe_pipe_cmds = {"sort", "uniq", "wc", "head", "tail", "grep", "tr", "cut", "sed"}

    parts = stripped.split("|")
    first = parts[0].strip()

    if not first.startswith("sed"):
        return None, "Command must start with 'sed'. Try again!"

    for pipe_part in parts[1:]:
        pipe_cmd = pipe_part.strip().split()[0] if pipe_part.strip() else ""
        if pipe_cmd not in safe_pipe_cmds:
            return None, f"Piping to '{pipe_cmd}' is not allowed in this sandbox. Allowed: {', '.join(sorted(safe_pipe_cmds))}"

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
        )
        output = result.stdout
        if result.returncode != 0 and not output:
            return None, f"sed error: {result.stderr.strip()}"
        return output, None
    except subprocess.TimeoutExpired:
        return None, "Command timed out (5s limit)"
    except Exception as e:
        return None, f"Error: {e}"


# ─── Main UI Screens ─────────────────────────────────────────────────────────

def show_lesson(state):
    lesson = LESSONS[state.current_lesson]
    idx = state.current_lesson
    total = len(LESSONS)

    clear_screen()

    # Header
    module_color = {
        "First Steps": C.GREEN,
        "Substitution Basics": C.BLUE,
        "Addresses & Ranges": C.YELLOW,
        "Delete & Insert": C.MAGENTA,
        "Advanced Substitution": C.CYAN,
        "Hold Space & Multi-line": C.RED,
        "Real-World Challenges": C.WHITE,
    }.get(lesson["module"], C.WHITE)

    mod_label = colored("[" + lesson["module"] + "]", module_color, C.BOLD)
    print(f"\n  {mod_label}  Lesson {idx + 1}/{total}")
    print(f"  {colored(lesson['title'], C.WHITE, C.BOLD)}")
    print(f"  {progress_bar(len(state.lessons_passed), total)}")
    hr()

    # Explanation
    print(lesson["explanation"])
    hr()

    # File preview
    if lesson["file"] not in ("*", "."):
        filepath = os.path.join(state.sandbox_dir, lesson["file"])
        print_file_preview(filepath)

    # Task
    print(f"\n  {colored('TASK:', C.YELLOW, C.BOLD)} {lesson['task']}")
    if lesson["file"] not in ("*", "."):
        print(colored(f"  (working with: {lesson['file']})", C.DIM))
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

    module_color = {
        "First Steps": C.GREEN,
        "Substitution Basics": C.BLUE,
        "Addresses & Ranges": C.YELLOW,
        "Delete & Insert": C.MAGENTA,
        "Advanced Substitution": C.CYAN,
        "Hold Space & Multi-line": C.RED,
        "Real-World Challenges": C.WHITE,
    }

    print(colored("\n  MODULES:\n", C.BOLD))
    for mod, indices in modules.items():
        color = module_color.get(mod, C.WHITE)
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
    print(f"    {colored('s', C.YELLOW, C.BOLD)}tart   — Start/continue lessons from where you left off")
    print(f"    {colored('j', C.YELLOW, C.BOLD)}ump N  — Jump to lesson N")
    print(f"    {colored('f', C.YELLOW, C.BOLD)}ree    — Free practice mode (open sandbox)")
    print(f"    {colored('q', C.YELLOW, C.BOLD)}uit    — Exit")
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

    print(f"""
  Try any sed command you want! Experiment freely.

  Commands:
    {colored('peek', C.YELLOW)} FILENAME  — Preview a file
    {colored('back', C.YELLOW)}           — Return to menu
    {colored('help', C.YELLOW)}           — Quick sed cheatsheet
""")
    hr()

    while True:
        try:
            cmd = input(colored("\n  sed-sandbox> ", C.CYAN, C.BOLD)).strip()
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
        if cmd.startswith("peek "):
            fname = cmd[5:].strip()
            filepath = os.path.join(state.sandbox_dir, fname)
            if os.path.exists(filepath):
                print_file_preview(filepath, max_lines=30)
            else:
                print(colored(f"  File not found: {fname}", C.RED))
                print(colored(f"  Available: {', '.join(sorted(SAMPLE_FILES.keys()))}", C.DIM))
            continue

        output, error = run_sed_command(cmd, state.sandbox_dir)
        if error:
            print(colored(f"  {error}", C.RED))
        elif output:
            for line in output.rstrip().split("\n"):
                print(f"  {line}")
        else:
            print(colored("  (no output)", C.DIM))


def show_cheatsheet():
    print(f"""
{colored("  SED CHEATSHEET", C.YELLOW, C.BOLD)}
{colored("  ══════════════", C.YELLOW)}

  {colored("Basic Syntax:", C.BOLD)}
    sed 'command' file          Run command on file
    sed -n 'command' file       Suppress default output
    sed -e 'cmd1' -e 'cmd2'    Multiple commands
    sed -i 'command' file       Edit file in-place (careful!)

  {colored("Commands:", C.BOLD)}
    s/old/new/       Substitute (first occurrence)
    s/old/new/g      Substitute (all occurrences)
    s/old/new/I      Case-insensitive match
    s/old/new/2      Replace 2nd occurrence
    d                Delete line
    p                Print line (use with -n)
    q                Quit after current line
    i\\text           Insert text before line
    a\\text           Append text after line
    c\\text           Change (replace) entire line
    y/abc/xyz/       Transliterate characters

  {colored("Addresses:", C.BOLD)}
    5                Line 5
    $                Last line
    /regex/          Lines matching regex
    5,10             Lines 5 through 10
    /start/,/end/    Range between patterns
    1~2              Every other line (odd)
    2~2              Every other line (even)

  {colored("Substitution Special:", C.BOLD)}
    &                Entire matched string
    \\1, \\2           Backreferences to \\(groups\\)
    s|old|new|       Alternate delimiter

  {colored("Multi-line / Hold Space:", C.BOLD)}
    N    Append next line to pattern space
    P    Print first line of pattern space
    D    Delete first line of pattern space
    h    Copy pattern space to hold space
    H    Append pattern space to hold space
    g    Copy hold space to pattern space
    G    Append hold space to pattern space
    x    Exchange pattern and hold spaces

  {colored("Flags:", C.BOLD)}
    -n          Suppress automatic printing
    -e CMD      Add command
    -i          In-place editing
    -r / -E     Extended regex (ERE)
""")


def show_completion(state):
    clear_screen()
    total = len(LESSONS)
    score = state.score

    print(colored("""
   ╔══════════════════════════════════════════════════╗
   ║                                                  ║
   ║            CONGRATULATIONS!                      ║
   ║                                                  ║
   ║     You've completed all sed lessons!            ║
   ║                                                  ║
   ╚══════════════════════════════════════════════════╝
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
        "Use sed -i.bak to create a backup before in-place edits!",
        "Try 'sed -E' for extended regex — no more escaping () and +.",
        "Combine sed with find: find . -name '*.txt' -exec sed -i 's/a/b/g' {} +",
        "Use sed '0,/pat/s/pat/rep/' to replace only the FIRST occurrence in a file.",
        "The 'y' command works like tr: sed 'y/abc/ABC/' transliterates characters.",
        "Chain sed commands with ; for complex transformations in a single pass.",
    ]
    import random
    print(colored(f"  Pro tip: {random.choice(tips)}", C.CYAN))
    print()


# ─── Lesson Runner ────────────────────────────────────────────────────────────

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

        # Execute the command
        output, error = run_sed_command(cmd, state.sandbox_dir)
        state.total_attempts += 1
        attempts += 1

        if error:
            print(colored(f"\n  {error}\n", C.RED))
            continue

        # Show output
        if output:
            print(colored("\n  Output:", C.BOLD))
            hr("·")
            for line in output.rstrip().split("\n"):
                print(f"    {line}")
            hr("·")
        else:
            print(colored("\n  (no output — sed produced nothing)\n", C.DIM))
            continue

        # Check if correct
        try:
            if lesson["check"](output, cmd):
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


# ─── Main Loop ────────────────────────────────────────────────────────────────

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
        print(colored("\n  Thanks for learning sed! Happy stream editing.\n", C.CYAN))


if __name__ == "__main__":
    main()
