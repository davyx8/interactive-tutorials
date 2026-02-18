#!/usr/bin/env python3
"""
grep-tutor: An interactive CLI app that teaches you grep from basics to advanced.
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
   ║    __ _ _ __ ___ _ __    ___ _   _| |_ ___  _ __ ║
   ║   / _` | '__/ _ \ '_ \  / __| | | | __/ _ \| '__|║
   ║  | (_| | | |  __/ |_) | \__ \ |_| | || (_) | |   ║
   ║   \__, |_|  \___| .__/  |___/\__,_|\__\___/|_|   ║
   ║   |___/         |_|                               ║
   ║                                                   ║
   ║        Interactive Grep Tutorial                  ║
   ╚══════════════════════════════════════════════════╝
"""
    print(colored(art, C.CYAN, C.BOLD))

# ─── Sandbox file system ──────────────────────────────────────────────────────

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

    "users.csv": textwrap.dedent("""\
        id,name,email,role,active
        1,Alice Johnson,alice@example.com,admin,true
        2,Bob Smith,bob@example.com,user,true
        3,Charlie Brown,charlie@example.com,user,false
        4,Diana Prince,diana@wonder.org,admin,true
        5,Eve Torres,eve@example.com,moderator,true
        6,Frank Castle,frank@punisher.net,user,false
        7,Grace Hopper,grace@navy.mil,admin,true
        8,Hank Pym,hank@avengers.org,user,true
        9,Ivy Chen,ivy@example.com,user,true
        10,Jack Ryan,jack@cia.gov,analyst,true
    """),

    "code.py": textwrap.dedent("""\
        #!/usr/bin/env python3
        import os
        import sys
        from typing import List, Optional

        # Configuration
        MAX_RETRIES = 3
        TIMEOUT = 30
        DEBUG = False

        class DatabaseConnection:
            def __init__(self, host: str, port: int = 5432):
                self.host = host
                self.port = port
                self._connection = None

            def connect(self):
                \"\"\"Establish database connection.\"\"\"
                for attempt in range(MAX_RETRIES):
                    try:
                        self._connection = self._create_socket()
                        print(f"Connected to {self.host}:{self.port}")
                        return True
                    except ConnectionError as e:
                        print(f"Attempt {attempt + 1} failed: {e}")
                return False

            def disconnect(self):
                if self._connection:
                    self._connection.close()
                    self._connection = None

            def execute(self, query: str, params: Optional[List] = None):
                if not self._connection:
                    raise RuntimeError("Not connected")
                # TODO: implement query execution
                pass

            def _create_socket(self):
                return None

        def main():
            db = DatabaseConnection("localhost")
            if db.connect():
                db.execute("SELECT * FROM users WHERE active = true")
                db.disconnect()
            else:
                sys.exit(1)

        if __name__ == "__main__":
            main()
    """),

    "config.yaml": textwrap.dedent("""\
        server:
          host: 0.0.0.0
          port: 8080
          workers: 4
          debug: false

        database:
          host: db.internal.example.com
          port: 5432
          name: production_db
          pool_size: 10
          ssl: true

        redis:
          host: cache.internal.example.com
          port: 6379
          ttl: 3600

        logging:
          level: INFO
          file: /var/log/app/server.log
          max_size: 100MB
          rotate: daily

        features:
          enable_cache: true
          enable_rate_limit: true
          rate_limit_per_minute: 100
          maintenance_mode: false
    """),

    "poems.txt": textwrap.dedent("""\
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

    "access.log": textwrap.dedent("""\
        192.168.1.100 - - [15/Jan/2024:08:23:01] "GET /index.html HTTP/1.1" 200 5120
        192.168.1.101 - - [15/Jan/2024:08:23:05] "POST /api/login HTTP/1.1" 200 340
        10.0.0.50 - - [15/Jan/2024:08:24:12] "GET /api/users HTTP/1.1" 200 8920
        192.168.1.100 - - [15/Jan/2024:08:25:33] "GET /admin/dashboard HTTP/1.1" 403 120
        10.0.0.51 - - [15/Jan/2024:08:25:34] "DELETE /api/users/5 HTTP/1.1" 204 0
        192.168.1.102 - - [15/Jan/2024:08:26:01] "GET /static/style.css HTTP/1.1" 304 0
        172.16.0.10 - - [15/Jan/2024:08:27:15] "POST /api/upload HTTP/1.1" 413 50
        192.168.1.100 - - [15/Jan/2024:08:28:00] "GET /api/health HTTP/1.1" 200 15
        10.0.0.50 - - [15/Jan/2024:08:30:22] "PUT /api/users/3 HTTP/1.1" 200 440
        192.168.1.103 - - [15/Jan/2024:08:31:00] "GET /favicon.ico HTTP/1.1" 404 0
        172.16.0.10 - - [15/Jan/2024:08:35:44] "POST /api/login HTTP/1.1" 401 30
        192.168.1.100 - - [15/Jan/2024:08:40:01] "GET /index.html HTTP/1.1" 200 5120
        10.0.0.52 - - [15/Jan/2024:09:00:00] "GET /api/reports HTTP/1.1" 200 15340
        192.168.1.101 - - [15/Jan/2024:09:15:30] "POST /api/logout HTTP/1.1" 200 10
        10.0.0.50 - - [15/Jan/2024:09:20:00] "GET /api/users?role=admin HTTP/1.1" 200 2100
    """),

    "emails.txt": textwrap.dedent("""\
        Contact our support team:
        john.doe@company.com
        Jane Smith <jane.smith@example.org>
        invalid-email@
        bob123@test.co.uk
        sales@big-corp.com
        @no-user.com
        admin@192.168.1.1
        user+tag@gmail.com
        first.last@subdomain.example.com
        noreply@localhost
        UPPERCASE@EXAMPLE.COM
        mixed.Case@Example.Org
    """),

    "numbers.txt": textwrap.dedent("""\
        Phone: (555) 123-4567
        Alt: 555.987.6543
        Cell: 555-111-2222
        International: +1-555-333-4444
        IP Address: 192.168.1.1
        Another IP: 10.0.0.255
        Gateway: 172.16.0.1
        Price: $19.99
        Tax: $2.50
        Total: $22.49
        Hex color: #FF5733
        Another hex: #00ff00
        RGB: rgb(255, 128, 0)
        Date: 2024-01-15
        Time: 14:30:00
        Timestamp: 2024-01-15T14:30:00Z
    """),
}


# ─── Precomputed strings (backslashes not allowed in f-string exprs <3.12) ──

_ESCAPED_DOT = colored("\\.", C.YELLOW)
_WORD_BOUNDARY = colored("\\b", C.YELLOW)
_IP_LIKE_PATTERN = colored("[0-9]{1,3}\\.[0-9]{1,3}", C.GREEN)

# ─── Lessons ──────────────────────────────────────────────────────────────────

LESSONS = [
    # ── Module 1: Basics ──
    {
        "module": "Basics",
        "title": "Simple String Search",
        "explanation": f"""
{colored("grep", C.YELLOW, C.BOLD)} searches for a pattern in a file and prints matching lines.

{colored("Syntax:", C.BOLD)}  grep {colored("PATTERN", C.GREEN)} {colored("FILE", C.CYAN)}

The simplest use: search for a literal string.
""",
        "file": "server.log",
        "task": "Find all lines containing 'ERROR' in server.log",
        "hint": "grep ERROR server.log",
        "check": lambda out, cmd: out.strip().count("\n") >= 3 and "ERROR" in out and "server.log" in cmd,
        "answer": "grep ERROR server.log",
    },
    {
        "module": "Basics",
        "title": "Case-Insensitive Search (-i)",
        "explanation": f"""
By default grep is case-sensitive. The {colored("-i", C.YELLOW, C.BOLD)} flag ignores case.

{colored("Syntax:", C.BOLD)}  grep {colored("-i", C.YELLOW)} {colored("PATTERN", C.GREEN)} {colored("FILE", C.CYAN)}
""",
        "file": "users.csv",
        "task": "Find all lines containing 'admin' (case-insensitive) in users.csv",
        "hint": "grep -i admin users.csv",
        "check": lambda out, cmd: "-i" in cmd and "admin" in out.lower() and out.strip().count("\n") >= 2,
        "answer": "grep -i admin users.csv",
    },
    {
        "module": "Basics",
        "title": "Show Line Numbers (-n)",
        "explanation": f"""
The {colored("-n", C.YELLOW, C.BOLD)} flag prefixes each matching line with its line number.
Super useful for finding WHERE something appears.

{colored("Syntax:", C.BOLD)}  grep {colored("-n", C.YELLOW)} {colored("PATTERN", C.GREEN)} {colored("FILE", C.CYAN)}
""",
        "file": "code.py",
        "task": "Find all lines containing 'def' in code.py, showing line numbers",
        "hint": "grep -n def code.py",
        "check": lambda out, cmd: "-n" in cmd and "def " in out and re.search(r"^\d+:", out, re.MULTILINE) is not None,
        "answer": "grep -n def code.py",
    },
    {
        "module": "Basics",
        "title": "Count Matches (-c)",
        "explanation": f"""
The {colored("-c", C.YELLOW, C.BOLD)} flag counts matching lines instead of printing them.

{colored("Syntax:", C.BOLD)}  grep {colored("-c", C.YELLOW)} {colored("PATTERN", C.GREEN)} {colored("FILE", C.CYAN)}
""",
        "file": "server.log",
        "task": "Count how many lines contain 'INFO' in server.log",
        "hint": "grep -c INFO server.log",
        "check": lambda out, cmd: "-c" in cmd and out.strip().isdigit() and int(out.strip()) >= 7,
        "answer": "grep -c INFO server.log",
    },
    {
        "module": "Basics",
        "title": "Invert Match (-v)",
        "explanation": f"""
The {colored("-v", C.YELLOW, C.BOLD)} flag inverts the match — it prints lines that do
{colored("NOT", C.RED, C.BOLD)} contain the pattern.

{colored("Syntax:", C.BOLD)}  grep {colored("-v", C.YELLOW)} {colored("PATTERN", C.GREEN)} {colored("FILE", C.CYAN)}
""",
        "file": "users.csv",
        "task": "Show all lines in users.csv that do NOT contain 'example.com'",
        "hint": "grep -v example.com users.csv",
        "check": lambda out, cmd: "-v" in cmd and "example.com" not in out and len(out.strip().splitlines()) >= 4,
        "answer": "grep -v example.com users.csv",
    },

    # ── Module 2: Context & Output Control ──
    {
        "module": "Context & Output",
        "title": "Show Context Lines (-A, -B, -C)",
        "explanation": f"""
See lines {colored("around", C.BOLD)} matches for context:

  {colored("-A N", C.YELLOW)}  Show N lines {colored("After", C.GREEN)} each match
  {colored("-B N", C.YELLOW)}  Show N lines {colored("Before", C.GREEN)} each match
  {colored("-C N", C.YELLOW)}  Show N lines of {colored("Context", C.GREEN)} (both before and after)

Example: grep {colored("-A 2", C.YELLOW)} ERROR server.log
""",
        "file": "server.log",
        "task": "Show each ERROR line plus 1 line after it in server.log",
        "hint": "grep -A 1 ERROR server.log",
        "check": lambda out, cmd: "-A" in cmd and "ERROR" in out and out.strip().count("\n") >= 7,
        "answer": "grep -A 1 ERROR server.log",
    },
    {
        "module": "Context & Output",
        "title": "Only Show Matching Part (-o)",
        "explanation": f"""
The {colored("-o", C.YELLOW, C.BOLD)} flag prints {colored("only", C.BOLD)} the matching part of each line,
not the entire line. Extremely useful with regex patterns.

{colored("Syntax:", C.BOLD)}  grep {colored("-o", C.YELLOW)} {colored("PATTERN", C.GREEN)} {colored("FILE", C.CYAN)}
""",
        "file": "emails.txt",
        "task": "Extract just the words before the @ symbol won't work alone — instead extract full email-like patterns. Use -o with a pattern to pull out strings containing '@' from emails.txt",
        "hint": "grep -o '[^ <]*@[^ >]*' emails.txt",
        "check": lambda out, cmd: "-o" in cmd and "@" in out and out.strip().count("\n") >= 5,
        "answer": "grep -o '[^ <]*@[^ >]*' emails.txt",
    },
    {
        "module": "Context & Output",
        "title": "Show Filenames Only (-l)",
        "explanation": f"""
The {colored("-l", C.YELLOW, C.BOLD)} flag prints only the {colored("filenames", C.BOLD)} that contain
a match — not the matching lines themselves.

Its inverse {colored("-L", C.YELLOW, C.BOLD)} prints files that do NOT match.
Great when searching across many files.
""",
        "file": "*",
        "task": "Find which files contain the word 'port' (search all files with *)",
        "hint": "grep -l port *",
        "check": lambda out, cmd: "-l" in cmd and ("server.log" in out or "config.yaml" in out),
        "answer": "grep -l port *",
    },

    # ── Module 3: Regular Expressions ──
    {
        "module": "Regex Basics",
        "title": "Dot Matches Any Character (.)",
        "explanation": f"""
In regex, {colored(".", C.YELLOW, C.BOLD)} matches {colored("any single character", C.BOLD)}.

  {colored("h.t", C.GREEN)}  matches 'hat', 'hot', 'hit', 'h3t', etc.
  {colored("c..e", C.GREEN)} matches 'code', 'cake', 'come', etc.

Be careful: . in grep regex is special — to match a literal dot,
escape it: {_ESCAPED_DOT}
""",
        "file": "config.yaml",
        "task": "Find lines that match the pattern 'host: ..' (host followed by any characters) in config.yaml",
        "hint": "grep 'host:.*' config.yaml",
        "check": lambda out, cmd: "host" in out and "config.yaml" in cmd,
        "answer": "grep 'host:' config.yaml",
    },
    {
        "module": "Regex Basics",
        "title": "Anchors: Start (^) and End ($)",
        "explanation": f"""
Anchors match {colored("positions", C.BOLD)}, not characters:

  {colored("^", C.YELLOW)}  matches the {colored("start", C.GREEN)} of a line
  {colored("$", C.YELLOW)}  matches the {colored("end", C.GREEN)} of a line

Examples:
  {colored("^ERROR", C.GREEN)}     lines starting with ERROR
  {colored("true$", C.GREEN)}      lines ending with 'true'
  {colored("^$", C.GREEN)}         empty lines
""",
        "file": "users.csv",
        "task": "Find lines that end with 'false' in users.csv",
        "hint": "grep 'false$' users.csv",
        "check": lambda out, cmd: ("false$" in cmd or "false'" in cmd) and "false" in out,
        "answer": "grep 'false$' users.csv",
    },
    {
        "module": "Regex Basics",
        "title": "Character Classes [...]",
        "explanation": f"""
{colored("[...]", C.YELLOW, C.BOLD)} matches any {colored("one character", C.BOLD)} from the set:

  {colored("[aeiou]", C.GREEN)}    any vowel
  {colored("[0-9]", C.GREEN)}      any digit
  {colored("[a-zA-Z]", C.GREEN)}   any letter
  {colored("[^0-9]", C.GREEN)}     NOT a digit (^ inside [] means negation)

Combine them:
  {colored("[0-9][0-9]:", C.GREEN)}  two digits followed by colon
""",
        "file": "access.log",
        "task": "Find lines containing HTTP status codes starting with 4 (like 403, 404, 413, 401) in access.log",
        "hint": "grep ' 4[0-9][0-9] ' access.log",
        "check": lambda out, cmd: "[" in cmd and ("40" in out or "41" in out) and "access.log" in cmd,
        "answer": "grep ' 4[0-9][0-9] ' access.log",
    },
    {
        "module": "Regex Basics",
        "title": "Quantifiers: *, +, ?",
        "explanation": f"""
Quantifiers control how many times a pattern repeats:

  {colored("*", C.YELLOW)}   zero or more  (basic grep)
  {colored("+", C.YELLOW)}   one or more   (needs {colored("-E", C.CYAN)} or {colored("egrep", C.CYAN)})
  {colored("?", C.YELLOW)}   zero or one   (needs {colored("-E", C.CYAN)} or {colored("egrep", C.CYAN)})

Examples:
  {colored("go*d", C.GREEN)}      gd, god, good, goood...
  {colored("go+d", C.GREEN)}      god, good, goood... (not gd)
  {colored("colou?r", C.GREEN)}   color OR colour

{colored("Important:", C.RED, C.BOLD)} + and ? require {colored("-E", C.YELLOW)} (extended regex) in grep!
""",
        "file": "server.log",
        "task": "Using extended regex (-E), find lines that contain a timestamp like HH:MM:SS (digits with colons) in server.log",
        "hint": "grep -E '[0-9]+:[0-9]+:[0-9]+' server.log",
        "check": lambda out, cmd: "-E" in cmd and "server.log" in cmd and ":" in out and len(out.strip().splitlines()) >= 5,
        "answer": "grep -E '[0-9]+:[0-9]+:[0-9]+' server.log",
    },

    # ── Module 4: Extended & Advanced Regex ──
    {
        "module": "Advanced Regex",
        "title": "Alternation (OR): |",
        "explanation": f"""
The pipe {colored("|", C.YELLOW, C.BOLD)} means OR — match this {colored("or", C.BOLD)} that.
Requires {colored("-E", C.YELLOW)} (extended regex).

  {colored("grep -E 'cat|dog' file", C.GREEN)}  matches lines with 'cat' OR 'dog'

You can chain multiple: {colored("'ERROR|WARN|FATAL'", C.GREEN)}
""",
        "file": "server.log",
        "task": "Find all lines that contain either 'ERROR' or 'WARN' in server.log",
        "hint": "grep -E 'ERROR|WARN' server.log",
        "check": lambda out, cmd: "-E" in cmd and "|" in cmd and "ERROR" in out and "WARN" in out,
        "answer": "grep -E 'ERROR|WARN' server.log",
    },
    {
        "module": "Advanced Regex",
        "title": "Word Boundary: \\b and -w",
        "explanation": f"""
Avoid partial matches with {colored("word boundaries", C.BOLD)}:

  {colored("-w", C.YELLOW)}          match whole words only
  {_WORD_BOUNDARY}         word boundary in regex (needs -E)

Without -w: grep 'on' matches 'on', 'conn{colored("on", C.RED)}', 'electr{colored("on", C.RED)}'...
With -w:    grep -w 'on' matches only the word 'on'
""",
        "file": "poems.txt",
        "task": "Find lines containing the whole word 'on' (not 'one', 'upon', etc.) in poems.txt",
        "hint": "grep -w 'on' poems.txt",
        "check": lambda out, cmd: ("-w" in cmd or "\\b" in cmd) and "on" in out and "poems.txt" in cmd,
        "answer": "grep -w 'on' poems.txt",
    },
    {
        "module": "Advanced Regex",
        "title": "Grouping with Parentheses",
        "explanation": f"""
{colored("(...)", C.YELLOW, C.BOLD)} groups patterns together (needs {colored("-E", C.YELLOW)}):

  {colored("(ab)+", C.GREEN)}          matches 'ab', 'abab', 'ababab'...
  {colored("(ERROR|WARN).*timeout", C.GREEN)}  ERROR or WARN followed by timeout

Groups + alternation is very powerful:
  {colored("(GET|POST|PUT|DELETE)", C.GREEN)}  match any HTTP method
""",
        "file": "access.log",
        "task": "Find all POST or PUT requests in access.log using grouping",
        "hint": "grep -E '(POST|PUT)' access.log",
        "check": lambda out, cmd: "-E" in cmd and ("(" in cmd) and ("POST" in out or "PUT" in out),
        "answer": "grep -E '(POST|PUT)' access.log",
    },
    {
        "module": "Advanced Regex",
        "title": "Repetition Counts {n,m}",
        "explanation": f"""
Specify exact repetition counts (needs {colored("-E", C.YELLOW)}):

  {colored("{n}", C.YELLOW)}     exactly n times
  {colored("{n,}", C.YELLOW)}    n or more times
  {colored("{n,m}", C.YELLOW)}   between n and m times

Examples:
  {colored("[0-9]{3}", C.GREEN)}          exactly 3 digits
  {colored("[a-z]{2,4}", C.GREEN)}        2 to 4 lowercase letters
  {_IP_LIKE_PATTERN}  IP-like pattern
""",
        "file": "numbers.txt",
        "task": "Find lines containing IP addresses (patterns like NNN.NNN.NNN.NNN) in numbers.txt using repetition",
        "hint": "grep -E '[0-9]{1,3}\\.[0-9]{1,3}\\.[0-9]{1,3}\\.[0-9]{1,3}' numbers.txt",
        "check": lambda out, cmd: "-E" in cmd and "{" in cmd and "." in out and "numbers.txt" in cmd and ("192" in out or "10.0" in out),
        "answer": "grep -E '[0-9]{1,3}\\.[0-9]{1,3}\\.[0-9]{1,3}\\.[0-9]{1,3}' numbers.txt",
    },

    # ── Module 5: Practical Superpowers ──
    {
        "module": "Practical Superpowers",
        "title": "Recursive Search (-r)",
        "explanation": f"""
{colored("-r", C.YELLOW, C.BOLD)} (or {colored("-R", C.YELLOW, C.BOLD)}) searches recursively through directories.

{colored("Syntax:", C.BOLD)}  grep {colored("-r", C.YELLOW)} {colored("PATTERN", C.GREEN)} {colored("DIRECTORY", C.CYAN)}

Combine with other flags:
  {colored("grep -rn 'TODO' .", C.GREEN)}    recursive + line numbers in current dir
  {colored("grep -rl 'bug' src/", C.GREEN)}  just list files with 'bug' under src/
""",
        "file": ".",
        "task": "Recursively search for 'true' in the current directory, showing line numbers",
        "hint": "grep -rn 'true' .",
        "check": lambda out, cmd: "-r" in cmd and "true" in out and len(out.strip().splitlines()) >= 3,
        "answer": "grep -rn true .",
    },
    {
        "module": "Practical Superpowers",
        "title": "Include/Exclude File Types (--include, --exclude)",
        "explanation": f"""
Filter which files grep searches through:

  {colored("--include='*.py'", C.YELLOW)}    only search .py files
  {colored("--exclude='*.log'", C.YELLOW)}   skip .log files
  {colored("--exclude-dir='.git'", C.YELLOW)} skip directories

Perfect combo: {colored("grep -rn --include='*.py' 'class' .", C.GREEN)}
""",
        "file": ".",
        "task": "Recursively search for 'host' but only in .yaml files",
        "hint": "grep -rn --include='*.yaml' 'host' .",
        "check": lambda out, cmd: "--include" in cmd and "host" in out and ".yaml" in cmd,
        "answer": "grep -rn --include='*.yaml' host .",
    },
    {
        "module": "Practical Superpowers",
        "title": "Multiple Patterns (-e)",
        "explanation": f"""
The {colored("-e", C.YELLOW, C.BOLD)} flag lets you specify {colored("multiple patterns", C.BOLD)}:

  grep {colored("-e", C.YELLOW)} pattern1 {colored("-e", C.YELLOW)} pattern2 file

Each -e adds another pattern to match (works like OR).
Alternative to -E 'pat1|pat2' and useful when patterns have
special characters.
""",
        "file": "server.log",
        "task": "Find lines containing 'ERROR' or 'WARN' or 'failed' using multiple -e flags",
        "hint": "grep -e ERROR -e WARN -e failed server.log",
        "check": lambda out, cmd: cmd.count("-e") >= 2 and ("ERROR" in out or "WARN" in out),
        "answer": "grep -e ERROR -e WARN -e failed server.log",
    },

    # ── Module 6: Real-World Challenges ──
    {
        "module": "Real-World Challenges",
        "title": "Log Analysis: Find Failed Requests",
        "explanation": f"""
{colored("Challenge time!", C.MAGENTA, C.BOLD)} Combine what you've learned.

Real sysadmins grep logs all day. Let's find all HTTP requests
that returned error status codes ({colored("4xx or 5xx", C.RED)}).

Combine: regex character classes + context flags as needed.
""",
        "file": "access.log",
        "task": "Find all requests with HTTP status 4xx (client errors) in access.log, show line numbers",
        "hint": "grep -n ' 4[0-9][0-9] ' access.log",
        "check": lambda out, cmd: "-n" in cmd and ("403" in out or "404" in out or "401" in out or "413" in out),
        "answer": "grep -n ' 4[0-9][0-9] ' access.log",
    },
    {
        "module": "Real-World Challenges",
        "title": "Extract Data: Get IP Addresses",
        "explanation": f"""
{colored("Data extraction", C.MAGENTA, C.BOLD)} is one of grep's superpowers when combined
with {colored("-o", C.YELLOW)} and regex.

Extract just the matching portion — perfect for pulling structured
data out of messy logs.
""",
        "file": "access.log",
        "task": "Extract only the IP addresses from access.log (use -o with a regex pattern)",
        "hint": "grep -oE '[0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+' access.log",
        "check": lambda out, cmd: "-o" in cmd and re.search(r"\d+\.\d+\.\d+\.\d+", out) is not None and "access.log" in cmd,
        "answer": "grep -oE '[0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+' access.log",
    },
    {
        "module": "Real-World Challenges",
        "title": "Security Audit: Find Sensitive Config",
        "explanation": f"""
{colored("Security task:", C.RED, C.BOLD)} Auditing configuration files for sensitive values
like passwords, keys, tokens, and secrets is a common security practice.

Use case-insensitive search to catch all variants.
""",
        "file": "config.yaml",
        "task": "Search config.yaml for lines containing 'ssl' or 'port' or 'host' (case-insensitive)",
        "hint": "grep -iE 'ssl|port|host' config.yaml",
        "check": lambda out, cmd: "-i" in cmd and ("ssl" in out.lower() or "port" in out.lower()) and "config.yaml" in cmd,
        "answer": "grep -iE 'ssl|port|host' config.yaml",
    },
    {
        "module": "Real-World Challenges",
        "title": "Code Review: Find TODOs and Debug Code",
        "explanation": f"""
{colored("Every codebase", C.MAGENTA, C.BOLD)} has leftover TODOs and debug statements.
Find them all before pushing to production!

Combine recursive search with pattern alternation.
""",
        "file": ".",
        "task": "Recursively find all lines with 'TODO', 'DEBUG', or 'FIXME' across all files, with line numbers",
        "hint": "grep -rnE 'TODO|DEBUG|FIXME' .",
        "check": lambda out, cmd: "-r" in cmd and "-n" in cmd and ("TODO" in out or "DEBUG" in out),
        "answer": "grep -rnE 'TODO|DEBUG|FIXME' .",
    },
    {
        "module": "Real-World Challenges",
        "title": "Pipeline Power: grep + sort + uniq",
        "explanation": f"""
{colored("Final boss!", C.RED, C.BOLD)} grep truly shines when piped with other commands.

  grep ... | {colored("sort", C.YELLOW)}           sort results
  grep ... | {colored("sort | uniq -c", C.YELLOW)}  count unique occurrences
  grep ... | {colored("wc -l", C.YELLOW)}           count matching lines
  grep ... | {colored("head -5", C.YELLOW)}          first 5 matches

Pipe grep output to sort and uniq to analyze patterns!
""",
        "file": "access.log",
        "task": "Extract all IP addresses from access.log, sort them, and count unique occurrences (pipe grep into sort | uniq -c)",
        "hint": "grep -oE '^[0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+' access.log | sort | uniq -c",
        "check": lambda out, cmd: "|" in cmd and ("sort" in cmd) and ("uniq" in cmd) and re.search(r"\d+", out) is not None,
        "answer": "grep -oE '^[0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+' access.log | sort | uniq -c",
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
        self.sandbox_dir = tempfile.mkdtemp(prefix="grep_tutor_")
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

def run_grep_command(cmd, cwd):
    """Execute a grep command safely in the sandbox."""
    # Only allow grep commands (and pipes to safe commands)
    stripped = cmd.strip()

    # Allow grep commands, potentially piped to sort/uniq/wc/head/tail
    safe_pipe_cmds = {"sort", "uniq", "wc", "head", "tail", "tee", "less", "more", "cat", "tr", "cut", "awk"}

    parts = stripped.split("|")
    first = parts[0].strip()

    if not (first.startswith("grep") or first.startswith("egrep") or first.startswith("fgrep")):
        return None, "Command must start with 'grep'. Try again!"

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
        if result.returncode == 2:
            return None, f"grep error: {result.stderr.strip()}"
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
        "Basics": C.GREEN,
        "Context & Output": C.BLUE,
        "Regex Basics": C.YELLOW,
        "Advanced Regex": C.MAGENTA,
        "Practical Superpowers": C.CYAN,
        "Real-World Challenges": C.RED,
    }.get(lesson["module"], C.WHITE)

    mod_name = lesson['module']
    print(f"\n  {colored(f'[{mod_name}]', module_color, C.BOLD)}  Lesson {idx + 1}/{total}")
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
        "Basics": C.GREEN,
        "Context & Output": C.BLUE,
        "Regex Basics": C.YELLOW,
        "Advanced Regex": C.MAGENTA,
        "Practical Superpowers": C.CYAN,
        "Real-World Challenges": C.RED,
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
  Try any grep command you want! Experiment freely.

  Commands:
    {colored('peek', C.YELLOW)} FILENAME  — Preview a file
    {colored('back', C.YELLOW)}           — Return to menu
    {colored('help', C.YELLOW)}           — Quick grep cheatsheet
""")
    hr()

    while True:
        try:
            cmd = input(colored("\n  grep-sandbox> ", C.CYAN, C.BOLD)).strip()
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

        output, error = run_grep_command(cmd, state.sandbox_dir)
        if error:
            print(colored(f"  {error}", C.RED))
        elif output:
            for line in output.rstrip().split("\n"):
                print(f"  {line}")
        else:
            print(colored("  (no output — grep found no matches)", C.DIM))


def show_cheatsheet():
    print(f"""
{colored("  GREP CHEATSHEET", C.YELLOW, C.BOLD)}
{colored("  ═══════════════", C.YELLOW)}

  {colored("Flags:", C.BOLD)}
    -i          Case-insensitive
    -n          Show line numbers
    -c          Count matches
    -v          Invert match (non-matching lines)
    -o          Print only matching part
    -l          List matching filenames
    -w          Whole word match
    -r/-R       Recursive search
    -E          Extended regex (enables + ? | {{}})
    -A N        N lines after match
    -B N        N lines before match
    -C N        N lines context (before + after)
    -e PATTERN  Multiple patterns
    --include   Include file pattern
    --exclude   Exclude file pattern

  {colored("Regex:", C.BOLD)}
    .           Any character
    ^           Start of line
    $           End of line
    [abc]       Character class
    [^abc]      Negated class
    [a-z]       Range
    *           Zero or more (basic)
    +           One or more (needs -E)
    ?           Zero or one (needs -E)
    {{n,m}}       Repetition count (needs -E)
    |           OR / alternation (needs -E)
    (...)       Grouping (needs -E)
    \\b          Word boundary (needs -E)
    \\.          Literal dot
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
   ║     You've completed all grep lessons!           ║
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
        "Try 'grep -P' for Perl-compatible regex (PCRE) with lookaheads!",
        "Use 'grep -z' for null-separated data (great with find -print0).",
        "ripgrep (rg) is a blazing-fast grep alternative worth learning.",
        "Combine grep with xargs for powerful batch operations.",
        "Use 'grep --color=always' in pipes to keep highlighting.",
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
        output, error = run_grep_command(cmd, state.sandbox_dir)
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
            print(colored("\n  (no output — grep found no matches)\n", C.DIM))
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
        print(colored("\n  Thanks for learning grep! Happy searching.\n", C.CYAN))


if __name__ == "__main__":
    main()
