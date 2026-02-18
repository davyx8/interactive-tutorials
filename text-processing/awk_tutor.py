#!/usr/bin/env python3
"""
awk-tutor: An interactive CLI app that teaches you awk from basics to advanced.
No dependencies required — just Python 3.6+.
"""

import subprocess
import tempfile
import os
import sys
import shutil
import textwrap
import re
import random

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

def colored(text, *codes):
    return "".join(codes) + text + C.RESET

def banner():
    art = r"""
   ╔══════════════════════════════════════════════════╗
   ║                                                  ║
   ║        __ ___      _| |__  ___ _   _| |_ ___  _ __  ║
   ║       / _` \ \ /\ / / | / /  | __| | | | __/ _ \| '__|║
   ║      | (_| |\ V  V /| |/ /   | |_| |_| | || (_) | |   ║
   ║       \__,_| \_/\_/ |_|_/     \__|\__,_|\__\___/|_|   ║
   ║                                                  ║
   ║          Interactive AWK Tutorial                ║
   ╚══════════════════════════════════════════════════╝
"""
    # The above art may not render perfectly, let's use a cleaner one
    art = r"""
   ╔══════════════════════════════════════════════════╗
   ║                                                  ║
   ║          __ ___      _| | __                     ║
   ║         / _` \ \ /\ / / |/ /                     ║
   ║        | (_| |\ V  V /|   <                      ║
   ║         \__,_| \_/\_/ |_|\_\    tutor             ║
   ║                                                  ║
   ║          Interactive AWK Tutorial                ║
   ╚══════════════════════════════════════════════════╝
"""
    print(colored(art, C.CYAN, C.BOLD))

# ─── Sandbox file system ──────────────────────────────────────────────────────

SAMPLE_FILES = {
    "employees.csv": textwrap.dedent("""\
        name,department,salary,years,city
        Alice Johnson,Engineering,95000,8,Seattle
        Bob Smith,Marketing,72000,3,New York
        Charlie Brown,Engineering,105000,12,Seattle
        Diana Prince,Sales,68000,2,Chicago
        Eve Torres,Engineering,112000,15,San Francisco
        Frank Castle,Marketing,65000,1,New York
        Grace Hopper,Engineering,130000,20,Seattle
        Hank Pym,Sales,78000,5,Chicago
        Ivy Chen,Marketing,71000,4,New York
        Jack Ryan,Engineering,98000,7,San Francisco
        Karen Page,Sales,82000,6,Chicago
        Leo Fitz,Engineering,88000,5,Seattle
        Mia Wallace,Marketing,75000,3,New York
        Nick Fury,Sales,91000,10,Chicago
        Olivia Pope,Engineering,115000,14,San Francisco
    """),

    "access.log": textwrap.dedent("""\
        192.168.1.100 GET /index.html 200 5120 0.023
        192.168.1.101 POST /api/login 200 340 0.145
        10.0.0.50 GET /api/users 200 8920 0.089
        192.168.1.100 GET /admin/dashboard 403 120 0.005
        10.0.0.51 DELETE /api/users/5 204 0 0.034
        192.168.1.102 GET /static/style.css 304 0 0.002
        172.16.0.10 POST /api/upload 413 50 1.230
        192.168.1.100 GET /api/health 200 15 0.001
        10.0.0.50 PUT /api/users/3 200 440 0.078
        192.168.1.103 GET /favicon.ico 404 0 0.003
        172.16.0.10 POST /api/login 401 30 0.112
        192.168.1.100 GET /index.html 200 5120 0.021
        10.0.0.52 GET /api/reports 200 15340 0.456
        192.168.1.101 POST /api/logout 200 10 0.008
        10.0.0.50 GET /api/users?role=admin 200 2100 0.067
    """),

    "scores.txt": textwrap.dedent("""\
        Alice 88 92 75 96
        Bob 72 65 80 70
        Charlie 95 98 92 97
        Diana 60 55 70 65
        Eve 85 90 88 92
        Frank 45 50 55 48
        Grace 100 98 95 99
        Hank 78 82 75 80
        Ivy 91 87 93 89
        Jack 68 72 65 70
    """),

    "inventory.txt": textwrap.dedent("""\
        Widget-A    electronics    25    19.99    Warehouse-1
        Widget-B    electronics    0     29.99    Warehouse-2
        Gadget-X    tools          150   9.50     Warehouse-1
        Gizmo-1     electronics    12    149.99   Warehouse-3
        Tool-Pro    tools          75    34.99    Warehouse-1
        Cable-USB   electronics    200   4.99     Warehouse-2
        Wrench-S    tools          30    12.50    Warehouse-3
        Battery-AA  electronics    500   1.99     Warehouse-1
        Drill-Max   tools          8     89.99    Warehouse-2
        Sensor-T    electronics    45    24.99    Warehouse-3
        Hammer-H    tools          60    15.99    Warehouse-1
        Chip-M1     electronics    0     299.99   Warehouse-2
        Pliers-G    tools          42    18.75    Warehouse-3
        Screen-4K   electronics    15    399.99   Warehouse-1
        Saw-Pro     tools          22    45.00    Warehouse-2
    """),

    "passwd": textwrap.dedent("""\
        root:x:0:0:root:/root:/bin/bash
        daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
        bin:x:2:2:bin:/bin:/usr/sbin/nologin
        sys:x:3:3:sys:/dev:/usr/sbin/nologin
        www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin
        nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin
        syslog:x:104:110::/home/syslog:/usr/sbin/nologin
        mysql:x:111:117:MySQL Server:/var/lib/mysql:/bin/false
        postgres:x:112:120:PostgreSQL admin:/var/lib/postgresql:/bin/bash
        redis:x:113:121::/var/lib/redis:/usr/sbin/nologin
        app:x:1000:1000:App User:/home/app:/bin/bash
        deploy:x:1001:1001:Deploy User:/home/deploy:/bin/bash
        jenkins:x:1002:1002:Jenkins CI:/var/lib/jenkins:/bin/bash
    """),

    "sales.dat": textwrap.dedent("""\
        2024-01-01 North Widget-A 50 19.99
        2024-01-01 South Gadget-X 30 9.50
        2024-01-02 North Widget-B 20 29.99
        2024-01-02 East  Gizmo-1  5  149.99
        2024-01-03 North Widget-A 45 19.99
        2024-01-03 South Cable-USB 100 4.99
        2024-01-04 East  Screen-4K 3  399.99
        2024-01-04 North Tool-Pro 25 34.99
        2024-01-05 South Widget-A 60 19.99
        2024-01-05 East  Gadget-X 40 9.50
        2024-01-06 North Chip-M1  2  299.99
        2024-01-06 South Drill-Max 10 89.99
        2024-01-07 East  Widget-A 35 19.99
        2024-01-07 North Battery-AA 200 1.99
        2024-01-08 South Sensor-T 15 24.99
    """),

    "multiline.txt": textwrap.dedent("""\
        === Server Report: Alpha ===
        Status: RUNNING
        CPU: 78%
        Memory: 4096MB
        Uptime: 45 days

        === Server Report: Beta ===
        Status: STOPPED
        CPU: 0%
        Memory: 0MB
        Uptime: 0 days

        === Server Report: Gamma ===
        Status: RUNNING
        CPU: 92%
        Memory: 8192MB
        Uptime: 120 days

        === Server Report: Delta ===
        Status: MAINTENANCE
        CPU: 15%
        Memory: 2048MB
        Uptime: 3 days
    """),

    "mixed_data.txt": textwrap.dedent("""\
        # Configuration Report - 2024
        # Generated automatically

        Server: web-01    Load: 2.45   Status: OK       Connections: 1502
        Server: web-02    Load: 1.78   Status: OK       Connections: 987
        Server: web-03    Load: 4.92   Status: WARN     Connections: 2341
        Server: db-01     Load: 3.15   Status: OK       Connections: 450
        Server: db-02     Load: 0.45   Status: OK       Connections: 122
        Server: cache-01  Load: 1.23   Status: OK       Connections: 3021
        Server: cache-02  Load: 5.67   Status: CRITICAL Connections: 4502
        Server: queue-01  Load: 0.89   Status: OK       Connections: 234

        # End of report
    """),

    "grades.txt": textwrap.dedent("""\
        Math:Alice:95
        Math:Bob:78
        Math:Charlie:88
        Science:Alice:92
        Science:Bob:65
        Science:Charlie:95
        English:Alice:88
        English:Bob:90
        English:Charlie:72
        History:Alice:76
        History:Bob:85
        History:Charlie:91
    """),
}

# ─── Lessons ──────────────────────────────────────────────────────────────────

LESSONS = [
    # ── Module 1: First Steps ──
    {
        "module": "First Steps",
        "title": "Print Every Line",
        "explanation": f"""
{colored("awk", C.YELLOW, C.BOLD)} processes text line by line, applying rules to each line.

The simplest awk program: {colored("{{print}}", C.GREEN)} prints every line.

{colored("Syntax:", C.BOLD)}  awk '{colored("{print}", C.GREEN)}' {colored("FILE", C.CYAN)}

This is equivalent to {colored("cat", C.DIM)} — but awk can do SO much more.
""",
        "file": "scores.txt",
        "task": "Print every line of scores.txt using awk",
        "hint": "awk '{print}' scores.txt",
        "check": lambda out, cmd: "Alice" in out and "Jack" in out and "awk" in cmd,
        "answer": "awk '{print}' scores.txt",
    },
    {
        "module": "First Steps",
        "title": "Fields: The Core of AWK ($1, $2, ...)",
        "explanation": f"""
AWK's superpower: it automatically splits each line into {colored("fields", C.BOLD)}.

  {colored("$0", C.YELLOW)}   the entire line
  {colored("$1", C.YELLOW)}   first field
  {colored("$2", C.YELLOW)}   second field
  {colored("$NF", C.YELLOW)}  last field
  {colored("NF", C.YELLOW)}   number of fields

By default, fields are split on {colored("whitespace", C.BOLD)} (spaces/tabs).

Example: awk '{{print {colored("$1", C.YELLOW)}}}' file   — print first field of each line
""",
        "file": "scores.txt",
        "task": "Print only the names (first field) from scores.txt",
        "hint": "awk '{print $1}' scores.txt",
        "check": lambda out, cmd: "Alice" in out and "Bob" in out and "$1" in cmd and "88" not in out,
        "answer": "awk '{print $1}' scores.txt",
    },
    {
        "module": "First Steps",
        "title": "Printing Multiple Fields",
        "explanation": f"""
Print multiple fields separated by commas in {colored("print", C.GREEN)}:

  awk '{{print {colored("$1, $3", C.YELLOW)}}}' file

Comma inserts the {colored("Output Field Separator (OFS)", C.BOLD)}, which is a space by default.

Without comma, fields are concatenated directly:
  {{print $1 $3}}   → "Alice75"
  {{print $1, $3}}  → "Alice 75"
""",
        "file": "scores.txt",
        "task": "Print each student's name and their third score (fields 1 and 4) from scores.txt",
        "hint": "awk '{print $1, $4}' scores.txt",
        "check": lambda out, cmd: "awk" in cmd and "$1" in cmd and "$4" in cmd and "Alice" in out,
        "answer": "awk '{print $1, $4}' scores.txt",
    },
    {
        "module": "First Steps",
        "title": "Custom Field Separator (-F)",
        "explanation": f"""
Not all data uses spaces! Use {colored("-F", C.YELLOW, C.BOLD)} to set the field separator:

  awk {colored("-F','", C.YELLOW)} '{{print $1}}' file.csv    — comma-separated
  awk {colored("-F':'", C.YELLOW)} '{{print $1}}' /etc/passwd  — colon-separated
  awk {colored('-F"\\t"', C.YELLOW)} '{{print $1}}' file.tsv   — tab-separated

You can also use a regex: awk -F'[,;]' '{{...}}'
""",
        "file": "employees.csv",
        "task": "Print the name and salary (fields 1 and 3) from employees.csv (comma-separated)",
        "hint": "awk -F',' '{print $1, $3}' employees.csv",
        "check": lambda out, cmd: "-F" in cmd and "Alice" in out and "95000" in out and "awk" in cmd,
        "answer": "awk -F',' '{print $1, $3}' employees.csv",
    },
    {
        "module": "First Steps",
        "title": "NR: Line Numbers",
        "explanation": f"""
{colored("NR", C.YELLOW, C.BOLD)} is a built-in variable — the current {colored("Record (line) Number", C.BOLD)}.

  awk '{{print {colored("NR", C.YELLOW)}, $0}}' file   — prepend line numbers

Other useful built-ins:
  {colored("NF", C.YELLOW)}   Number of Fields in current line
  {colored("NR", C.YELLOW)}   Current line Number (Record)
  {colored("FS", C.YELLOW)}   Field Separator (input)
  {colored("OFS", C.YELLOW)}  Output Field Separator
""",
        "file": "scores.txt",
        "task": "Print each line of scores.txt with its line number prepended",
        "hint": "awk '{print NR, $0}' scores.txt",
        "check": lambda out, cmd: "NR" in cmd and "1 " in out and "Alice" in out,
        "answer": "awk '{print NR, $0}' scores.txt",
    },

    # ── Module 2: Patterns & Filtering ──
    {
        "module": "Patterns & Filtering",
        "title": "Pattern Matching (like grep)",
        "explanation": f"""
AWK can filter lines with {colored("patterns", C.BOLD)} before the action:

  awk '{colored("/pattern/", C.YELLOW)} {{print}}' file

This prints only lines matching the regex — like grep, but with
awk's field processing power.

  awk '/ERROR/ {{print $1, $4}}' log   — grep + field extraction!
""",
        "file": "access.log",
        "task": "Print only the lines containing 'POST' from access.log",
        "hint": "awk '/POST/ {print}' access.log",
        "check": lambda out, cmd: "awk" in cmd and "POST" in out and "GET" not in out,
        "answer": "awk '/POST/' access.log",
    },
    {
        "module": "Patterns & Filtering",
        "title": "Comparison Operators",
        "explanation": f"""
Filter with {colored("conditions", C.BOLD)} on fields:

  awk '{colored("$3 > 100", C.YELLOW)}' file         — field 3 greater than 100
  awk '{colored('$1 == "Alice"', C.YELLOW)}' file     — field 1 equals "Alice"
  awk '{colored("$NF < 0.05", C.YELLOW)}' file        — last field less than 0.05

Operators: {colored("==  !=  <  >  <=  >=", C.GREEN)}

String comparison: {colored('$2 == "North"', C.GREEN)}
Numeric comparison: {colored("$4 > 100", C.GREEN)}
""",
        "file": "access.log",
        "task": "Print lines from access.log where the status code (field 4) is greater than or equal to 400",
        "hint": "awk '$4 >= 400' access.log",
        "check": lambda out, cmd: "awk" in cmd and ("$4" in cmd or "$4" in cmd) and (">=" in cmd or "> 399" in cmd or ">= 400" in cmd) and ("403" in out or "404" in out or "413" in out or "401" in out) and "200" not in out,
        "answer": "awk '$4 >= 400' access.log",
    },
    {
        "module": "Patterns & Filtering",
        "title": "Combining Conditions (&& ||)",
        "explanation": f"""
Combine conditions with logical operators:

  {colored("&&", C.YELLOW)}   AND — both must be true
  {colored("||", C.YELLOW)}   OR  — either can be true
  {colored("!", C.YELLOW)}    NOT — invert condition

Examples:
  awk '{colored('$2 == "Engineering" && $3 > 100000', C.GREEN)}' file
  awk '{colored('$4 >= 400 || $6 > 1.0', C.GREEN)}' log
""",
        "file": "employees.csv",
        "task": "Find employees in Engineering with salary over 100000 (fields 2 and 3, comma-separated)",
        "hint": "awk -F',' '$2 == \"Engineering\" && $3 > 100000' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "&&" in cmd and ("Engineering" in out) and ("105000" in out or "112000" in out or "130000" in out or "115000" in out),
        "answer": "awk -F',' '$2 == \"Engineering\" && $3 > 100000' employees.csv",
    },
    {
        "module": "Patterns & Filtering",
        "title": "Regex Match on Specific Fields (~)",
        "explanation": f"""
The {colored("~", C.YELLOW, C.BOLD)} operator tests a regex against a {colored("specific field", C.BOLD)}:

  awk '{colored('$2 ~ /^Eng/', C.GREEN)}' file    — field 2 starts with "Eng"
  awk '{colored('$1 !~ /test/', C.GREEN)}' file    — field 1 does NOT contain "test"

{colored("~", C.YELLOW)}  means "matches"
{colored("!~", C.YELLOW)} means "does not match"

Much more precise than /pattern/ which searches the whole line.
""",
        "file": "inventory.txt",
        "task": "Find all items in inventory.txt where the category (field 2) matches 'tools'",
        "hint": "awk '$2 ~ /tools/' inventory.txt",
        "check": lambda out, cmd: "awk" in cmd and "~" in cmd and "tools" in out.lower() and "electronics" not in out,
        "answer": "awk '$2 ~ /tools/' inventory.txt",
    },

    # ── Module 3: Actions & Formatting ──
    {
        "module": "Actions & Formatting",
        "title": "Formatted Output with printf",
        "explanation": f"""
{colored("printf", C.YELLOW, C.BOLD)} gives precise control over output (like C's printf):

  {colored("%-10s", C.GREEN)}  left-aligned string, 10 chars wide
  {colored("%d", C.GREEN)}      integer
  {colored("%f", C.GREEN)}      floating point
  {colored("%.2f", C.GREEN)}    float with 2 decimal places
  {colored("%10d", C.GREEN)}    right-aligned integer, 10 chars wide

Example:
  awk '{{printf {colored('"%-15s $%d\\n", $1, $3', C.GREEN)}}}' file
""",
        "file": "employees.csv",
        "task": "Print name and salary from employees.csv formatted as 'Name: <name>  Salary: $<salary>' using printf (comma-separated input)",
        "hint": "awk -F',' '{printf \"Name: %-20s Salary: $%d\\n\", $1, $3}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "printf" in cmd and "Name" in out and "$" in out,
        "answer": "awk -F',' '{printf \"Name: %-20s Salary: $%d\\n\", $1, $3}' employees.csv",
    },
    {
        "module": "Actions & Formatting",
        "title": "Arithmetic in AWK",
        "explanation": f"""
AWK handles math natively — no need for external tools:

  {colored("+  -  *  /  %", C.YELLOW)}  (add, subtract, multiply, divide, modulo)
  {colored("^", C.YELLOW)} or {colored("**", C.YELLOW)}              exponentiation

Calculate on the fly:
  awk '{{print $1, {colored("$2 * $3", C.GREEN)}}}' file
  awk '{{print $1, {colored("($2 + $3 + $4) / 3", C.GREEN)}}}' file
""",
        "file": "scores.txt",
        "task": "Print each student's name and their average score (average of fields 2-5) from scores.txt",
        "hint": "awk '{print $1, ($2+$3+$4+$5)/4}' scores.txt",
        "check": lambda out, cmd: "awk" in cmd and "/" in cmd and "Alice" in out and re.search(r"\d+\.?\d*", out.split("Alice")[1][:20]) is not None,
        "answer": "awk '{print $1, ($2+$3+$4+$5)/4}' scores.txt",
    },
    {
        "module": "Actions & Formatting",
        "title": "String Concatenation & Custom OFS",
        "explanation": f"""
In AWK, strings concatenate by just placing them next to each other:

  awk '{{print {colored('$1 " - " $2', C.GREEN)}}}' file

Or set the {colored("Output Field Separator", C.BOLD)}:
  awk '{colored('BEGIN{{OFS=","}}', C.YELLOW)} {{print $1, $3, $5}}' file

  {colored("BEGIN", C.YELLOW)} runs once before any input is processed.
""",
        "file": "scores.txt",
        "task": "Print scores.txt as CSV format: name,score1,score2,score3,score4 (set OFS to comma)",
        "hint": "awk 'BEGIN{OFS=\",\"} {print $1,$2,$3,$4,$5}' scores.txt",
        "check": lambda out, cmd: "awk" in cmd and "OFS" in cmd and "Alice," in out and "," in out,
        "answer": "awk 'BEGIN{OFS=\",\"} {print $1,$2,$3,$4,$5}' scores.txt",
    },

    # ── Module 4: BEGIN/END & Aggregation ──
    {
        "module": "BEGIN/END & Aggregation",
        "title": "BEGIN and END Blocks",
        "explanation": f"""
{colored("BEGIN", C.YELLOW, C.BOLD)} runs {colored("before", C.GREEN)} processing any lines.
{colored("END", C.YELLOW, C.BOLD)} runs {colored("after", C.GREEN)} all lines are processed.

  awk '
    {colored("BEGIN", C.YELLOW)} {{ print "=== Report ===" }}
          {{ print $0 }}
    {colored("END", C.YELLOW)}   {{ print "=== Done ===" }}
  ' file

{colored("BEGIN", C.YELLOW)}: headers, initialization
{colored("END", C.YELLOW)}:   summaries, totals, final output
""",
        "file": "scores.txt",
        "task": "Print a header 'Student Scores', then all lines, then a footer 'Total students: N' showing the count",
        "hint": "awk 'BEGIN{print \"Student Scores\"} {print} END{print \"Total students:\", NR}' scores.txt",
        "check": lambda out, cmd: "awk" in cmd and "BEGIN" in cmd and "END" in cmd and "Student" in out and ("10" in out or "NR" in cmd),
        "answer": "awk 'BEGIN{print \"Student Scores\"} {print} END{print \"Total students:\", NR}' scores.txt",
    },
    {
        "module": "BEGIN/END & Aggregation",
        "title": "Summing Values",
        "explanation": f"""
AWK variables start at {colored("0", C.GREEN)} by default (no declaration needed!).

Accumulate values across lines:
  awk '{{ {colored("sum += $3", C.YELLOW)} }} END {{ print {colored('"Total:", sum', C.GREEN)} }}' file

This is enormously powerful — you get column totals in one line.
No spreadsheet needed!
""",
        "file": "employees.csv",
        "task": "Calculate the total salary of all employees (field 3, comma-separated)",
        "hint": "awk -F',' '{sum += $3} END{print \"Total salary:\", sum}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "sum" in cmd.lower() and "END" in cmd and re.search(r"1[0-9]{6}", out) is not None,
        "answer": "awk -F',' '{sum += $3} END{print \"Total salary:\", sum}' employees.csv",
    },
    {
        "module": "BEGIN/END & Aggregation",
        "title": "Counting with Conditions",
        "explanation": f"""
Combine patterns with counters for conditional counting:

  awk '{colored('/pattern/ {count++}', C.GREEN)} END {{print count}}' file

Or with field conditions:
  awk '{colored('$3 > 100 {count++}', C.GREEN)} END {{print count}}' file

Variables auto-initialize to 0, so {colored("count++", C.YELLOW)} just works.
""",
        "file": "access.log",
        "task": "Count how many requests returned status 200 (field 4) in access.log",
        "hint": "awk '$4 == 200 {count++} END{print count}' access.log",
        "check": lambda out, cmd: "awk" in cmd and "END" in cmd and out.strip().split("\n")[-1].strip().isdigit(),
        "answer": "awk '$4 == 200 {count++} END{print count}' access.log",
    },
    {
        "module": "BEGIN/END & Aggregation",
        "title": "Min, Max, Average",
        "explanation": f"""
Find extremes by tracking values:

  awk 'BEGIN {{ max = 0 }}
       {{ if ($3 > max) max = $3 }}
       END {{ print "Max:", max }}' file

For {colored("average", C.BOLD)}: accumulate sum and count, divide in END.
For {colored("min", C.BOLD)}: initialize with first value using NR==1.
""",
        "file": "employees.csv",
        "task": "Find the highest salary in employees.csv (field 3, comma-separated). Print just the max value.",
        "hint": "awk -F',' '$3 > max {max = $3} END{print max}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "130000" in out,
        "answer": "awk -F',' '$3 > max {max = $3} END{print max}' employees.csv",
    },

    # ── Module 5: Arrays & Grouping ──
    {
        "module": "Arrays & Grouping",
        "title": "Associative Arrays",
        "explanation": f"""
AWK has {colored("associative arrays", C.BOLD)} (like dicts/maps) — incredibly powerful!

  awk '{{ {colored('count[$2]++', C.YELLOW)} }} END {{ {colored('for (k in count) print k, count[k]', C.GREEN)} }}' file

This counts occurrences of each unique value in field 2.

Arrays are indexed by {colored("strings", C.BOLD)}, not just numbers.
No declaration needed — they grow automatically.
""",
        "file": "employees.csv",
        "task": "Count how many employees are in each department (field 2, comma-separated)",
        "hint": "awk -F',' '{dept[$2]++} END{for (d in dept) print d, dept[d]}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "for" in cmd and "Engineering" in out and re.search(r"[0-9]", out) is not None,
        "answer": "awk -F',' '{dept[$2]++} END{for (d in dept) print d, dept[d]}' employees.csv",
    },
    {
        "module": "Arrays & Grouping",
        "title": "Group-By Aggregation (SUM)",
        "explanation": f"""
The real magic: {colored("GROUP BY + SUM", C.BOLD)} in one awk command.

  awk '{{ {colored('total[$2] += $3', C.YELLOW)} }}
       END {{ {colored('for (k in total) print k, total[k]', C.GREEN)} }}' file

This is like SQL: SELECT dept, SUM(salary) FROM employees GROUP BY dept

You can do GROUP BY with any aggregation: sum, count, avg, min, max.
""",
        "file": "sales.dat",
        "task": "Calculate total revenue (quantity * price = field 4 * field 5) per region (field 2) from sales.dat",
        "hint": "awk '{rev[$2] += $4 * $5} END{for (r in rev) printf \"%s: $%.2f\\n\", r, rev[r]}' sales.dat",
        "check": lambda out, cmd: "awk" in cmd and "for" in cmd and ("North" in out or "South" in out or "East" in out),
        "answer": "awk '{rev[$2] += $4 * $5} END{for (r in rev) printf \"%s: $%.2f\\n\", r, rev[r]}' sales.dat",
    },
    {
        "module": "Arrays & Grouping",
        "title": "Multi-Key Grouping",
        "explanation": f"""
Use string concatenation for {colored("composite keys", C.BOLD)}:

  awk '{{ {colored('data[$1 "," $2] += $3', C.YELLOW)} }}
       END {{ for (k in data) print k, data[k] }}' file

AWK arrays have no nesting, so a combined string key is the trick.

The {colored("delete", C.YELLOW)} keyword removes array elements:
  delete array[key]
""",
        "file": "grades.txt",
        "task": "Using colon-separated grades.txt, calculate each student's average across all subjects. Print student name and average.",
        "hint": "awk -F':' '{sum[$2]+=$3; count[$2]++} END{for (s in sum) print s, sum[s]/count[s]}' grades.txt",
        "check": lambda out, cmd: "awk" in cmd and "-F" in cmd and "Alice" in out and re.search(r"\d+\.?\d*", out) is not None,
        "answer": "awk -F':' '{sum[$2]+=$3; count[$2]++} END{for (s in sum) print s, sum[s]/count[s]}' grades.txt",
    },

    # ── Module 6: Built-in Functions ──
    {
        "module": "Built-in Functions",
        "title": "String Functions: substr, length, index",
        "explanation": f"""
AWK has powerful {colored("string functions", C.BOLD)}:

  {colored("length(s)", C.YELLOW)}         length of string
  {colored("substr(s, start, len)", C.YELLOW)}  substring extraction
  {colored("index(s, target)", C.YELLOW)}   find position of target in s
  {colored("split(s, arr, sep)", C.YELLOW)} split string into array
  {colored("toupper(s)", C.YELLOW)}         convert to uppercase
  {colored("tolower(s)", C.YELLOW)}         convert to lowercase

Example: awk '{{print toupper($1)}}' file
""",
        "file": "employees.csv",
        "task": "Print employee names in UPPERCASE from employees.csv (comma-separated)",
        "hint": "awk -F',' '{print toupper($1)}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "toupper" in cmd and "ALICE" in out,
        "answer": "awk -F',' '{print toupper($1)}' employees.csv",
    },
    {
        "module": "Built-in Functions",
        "title": "sub() and gsub(): Search & Replace",
        "explanation": f"""
{colored("sub()", C.YELLOW, C.BOLD)} replaces the {colored("first", C.BOLD)} match. {colored("gsub()", C.YELLOW, C.BOLD)} replaces {colored("all", C.BOLD)}.

  {colored("sub(/old/, \"new\", target)", C.GREEN)}     first occurrence
  {colored("gsub(/old/, \"new\", target)", C.GREEN)}    all occurrences
  {colored("gsub(/old/, \"new\")", C.GREEN)}            operates on $0 (whole line)

Example:
  awk '{{gsub(/,/, " | "); print}}' file.csv   — replace commas with " | "
""",
        "file": "employees.csv",
        "task": "Replace all commas with tabs in employees.csv and print the result",
        "hint": "awk '{gsub(/,/, \"\\t\"); print}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "gsub" in cmd and "," not in out and "Alice" in out,
        "answer": "awk '{gsub(/,/, \"\\t\"); print}' employees.csv",
    },
    {
        "module": "Built-in Functions",
        "title": "match() and Regex Extraction",
        "explanation": f"""
{colored("match(string, regex)", C.YELLOW, C.BOLD)} finds WHERE a pattern occurs:

  Returns the {colored("position", C.GREEN)} of the match (0 if no match).
  Sets {colored("RSTART", C.YELLOW)} (start position) and {colored("RLENGTH", C.YELLOW)} (match length).

Extract the match with substr:
  awk '{{ if (match($0, /[0-9]+\\.[0-9]+/))
           print substr($0, RSTART, RLENGTH) }}'
""",
        "file": "access.log",
        "task": "Extract and print the URL path (field 3) and response time (field 6) from access.log",
        "hint": "awk '{print $3, $6}' access.log",
        "check": lambda out, cmd: "awk" in cmd and "/" in out and re.search(r"0\.\d+", out) is not None and "GET" not in out,
        "answer": "awk '{print $3, $6}' access.log",
    },

    # ── Module 7: Control Flow ──
    {
        "module": "Control Flow",
        "title": "If/Else Statements",
        "explanation": f"""
AWK has full {colored("if/else", C.YELLOW, C.BOLD)} control flow:

  awk '{{
    if ($3 > 100000)
      print $1, {colored('"HIGH"', C.GREEN)}
    else if ($3 > 70000)
      print $1, {colored('"MED"', C.YELLOW)}
    else
      print $1, {colored('"LOW"', C.RED)}
  }}' file
""",
        "file": "employees.csv",
        "task": "Categorize employees: print name and 'Senior' if years (field 4) >= 10, else 'Junior' (comma-separated)",
        "hint": "awk -F',' '{if ($4 >= 10) print $1, \"Senior\"; else print $1, \"Junior\"}' employees.csv",
        "check": lambda out, cmd: "awk" in cmd and "if" in cmd and "Senior" in out and "Junior" in out,
        "answer": "awk -F',' '{if ($4 >= 10) print $1, \"Senior\"; else print $1, \"Junior\"}' employees.csv",
    },
    {
        "module": "Control Flow",
        "title": "Ternary Operator",
        "explanation": f"""
The {colored("ternary operator", C.YELLOW, C.BOLD)} is a compact if/else:

  {colored("condition ? true_value : false_value", C.GREEN)}

Example:
  awk '{{print $1, ({colored("$3 > 90 ? \"PASS\" : \"FAIL\"", C.GREEN)})}}'

Clean, concise, and very awk-like.
""",
        "file": "scores.txt",
        "task": "Print each student's name and 'PASS' if their first score (field 2) >= 70, else 'FAIL'",
        "hint": "awk '{print $1, ($2 >= 70 ? \"PASS\" : \"FAIL\")}' scores.txt",
        "check": lambda out, cmd: "awk" in cmd and "?" in cmd and "PASS" in out and "FAIL" in out,
        "answer": "awk '{print $1, ($2 >= 70 ? \"PASS\" : \"FAIL\")}' scores.txt",
    },
    {
        "module": "Control Flow",
        "title": "next and exit",
        "explanation": f"""
{colored("next", C.YELLOW, C.BOLD)} skips to the next line immediately (like continue).
{colored("exit", C.YELLOW, C.BOLD)} stops processing entirely.

  awk '/^#/ {{next}} {{print}}' file   — skip comment lines
  awk '{{print}} NR==5 {{exit}}' file   — print first 5 lines only

{colored("next", C.YELLOW)} is great for skipping headers, comments, or blank lines.
""",
        "file": "mixed_data.txt",
        "task": "Print all lines from mixed_data.txt, skipping lines that start with # (comments) and blank lines",
        "hint": "awk '/^#/{next} /^$/{next} {print}' mixed_data.txt",
        "check": lambda out, cmd: "awk" in cmd and "next" in cmd and "#" not in out and "Server" in out,
        "answer": "awk '/^#/{next} /^$/{next} {print}' mixed_data.txt",
    },

    # ── Module 8: Real-World Challenges ──
    {
        "module": "Real-World Challenges",
        "title": "Parse /etc/passwd Style Files",
        "explanation": f"""
{colored("Challenge time!", C.MAGENTA, C.BOLD)} The passwd file uses {colored(":", C.YELLOW)} as separator.

Fields: username:password:uid:gid:description:home:shell

Real sysadmins parse this all the time to find:
- Users with specific shells
- Users above certain UID thresholds
- Service accounts vs. human users
""",
        "file": "passwd",
        "task": "Find all users with /bin/bash as their shell (field 7) from the passwd file, print their username and home directory (fields 1 and 6)",
        "hint": "awk -F':' '$7 == \"/bin/bash\" {print $1, $6}' passwd",
        "check": lambda out, cmd: "awk" in cmd and "-F" in cmd and "root" in out and "bash" in cmd,
        "answer": "awk -F':' '$7 == \"/bin/bash\" {print $1, $6}' passwd",
    },
    {
        "module": "Real-World Challenges",
        "title": "Inventory Report with Totals",
        "explanation": f"""
{colored("Business report!", C.MAGENTA, C.BOLD)} Generate a formatted inventory value report.

inventory.txt has: item, category, quantity, price, warehouse

Calculate {colored("value = quantity * price", C.GREEN)} for each item,
and show the {colored("grand total", C.BOLD)} at the end.
""",
        "file": "inventory.txt",
        "task": "Print each item name, quantity, price, and calculated value (qty*price), then print the grand total value at the end",
        "hint": "awk '{val=$3*$4; total+=val; printf \"%-12s qty:%-4d price:$%-8.2f value:$%.2f\\n\",$1,$3,$4,val} END{printf \"Grand Total: $%.2f\\n\",total}' inventory.txt",
        "check": lambda out, cmd: "awk" in cmd and "END" in cmd and ("total" in cmd.lower() or "sum" in cmd.lower() or "Total" in out or "total" in out),
        "answer": "awk '{val=$3*$4; total+=val; printf \"%-12s qty:%-4d price:$%-8.2f value:$%.2f\\n\",$1,$3,$4,val} END{printf \"Grand Total: $%.2f\\n\",total}' inventory.txt",
    },
    {
        "module": "Real-World Challenges",
        "title": "Top-N Analysis",
        "explanation": f"""
{colored("Pipeline power!", C.MAGENTA, C.BOLD)} AWK + sort + head = instant analytics.

AWK can compute derived fields, then pipe to sort for ranking.

  awk '{{...}}' file | {colored("sort -t',' -k2 -nr", C.YELLOW)} | {colored("head -5", C.YELLOW)}

Or sort within awk using arrays (more advanced).
""",
        "file": "employees.csv",
        "task": "Find the top 3 highest-paid employees: print name and salary, sorted by salary descending (pipe awk to sort and head)",
        "hint": "awk -F',' 'NR>1{print $3, $1}' employees.csv | sort -rn | head -3",
        "check": lambda out, cmd: "awk" in cmd and "|" in cmd and "sort" in cmd and ("130000" in out or "Grace" in out),
        "answer": "awk -F',' 'NR>1{print $3, $1}' employees.csv | sort -rn | head -3",
    },
    {
        "module": "Real-World Challenges",
        "title": "Log Analysis: Slow Requests",
        "explanation": f"""
{colored("Performance debugging!", C.MAGENTA, C.BOLD)} Find the slowest API requests.

access.log has response time in field 6 (seconds).
Find requests that took longer than a threshold.

Combine: field comparison + formatted output.
""",
        "file": "access.log",
        "task": "Find requests slower than 0.1 seconds (field 6 > 0.1). Print the method, URL, status, and response time.",
        "hint": "awk '$6 > 0.1 {print $2, $3, $4, $6\"s\"}' access.log",
        "check": lambda out, cmd: "awk" in cmd and "0.1" in cmd and ("POST" in out or "GET" in out) and ("0.1" in out or "1.2" in out or "0.4" in out or "0.14" in out),
        "answer": "awk '$6 > 0.1 {print $2, $3, $4, $6\"s\"}' access.log",
    },
    {
        "module": "Real-World Challenges",
        "title": "Data Transformation: Pivot",
        "explanation": f"""
{colored("Final boss!", C.RED, C.BOLD)} Transform data shape — like a spreadsheet pivot.

grades.txt has: Subject:Student:Grade (colon-separated)

Pivot this so each student shows all their grades on one line.
This requires {colored("associative arrays", C.BOLD)} and careful END block logic.
""",
        "file": "grades.txt",
        "task": "Create a summary: for each student, print their name and all subject:grade pairs on one line",
        "hint": "awk -F':' '{data[$2] = data[$2] \" \" $1\":\"$3} END{for (s in data) print s, data[s]}' grades.txt",
        "check": lambda out, cmd: "awk" in cmd and "END" in cmd and "for" in cmd and "Alice" in out and ("Math" in out or "Science" in out),
        "answer": "awk -F':' '{data[$2] = data[$2] \" \" $1\":\"$3} END{for (s in data) print s, data[s]}' grades.txt",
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
        self.sandbox_dir = tempfile.mkdtemp(prefix="awk_tutor_")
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

def progress_bar(current, total, width=30):
    filled = int(width * current / total) if total > 0 else 0
    bar = colored("█" * filled, C.GREEN) + colored("░" * (width - filled), C.DIM)
    pct = int(100 * current / total) if total > 0 else 0
    return f"[{bar}] {pct}% ({current}/{total})"

def print_file_preview(filepath, max_lines=12):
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

def run_awk_command(cmd, cwd):
    """Execute an awk command safely in the sandbox."""
    stripped = cmd.strip()
    parts = stripped.split("|")
    first = parts[0].strip()

    if not (first.startswith("awk") or first.startswith("gawk") or first.startswith("mawk")):
        return None, "Command must start with 'awk'. Try again!"

    safe_pipe_cmds = {"sort", "uniq", "wc", "head", "tail", "tee", "tr", "cut", "grep", "sed", "paste", "column"}
    for pipe_part in parts[1:]:
        pipe_cmd = pipe_part.strip().split()[0] if pipe_part.strip() else ""
        if pipe_cmd not in safe_pipe_cmds:
            return None, f"Piping to '{pipe_cmd}' is not allowed. Allowed: {', '.join(sorted(safe_pipe_cmds))}"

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
        if result.returncode != 0 and result.stderr:
            return None, f"awk error: {result.stderr.strip()}"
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

    module_color = {
        "First Steps": C.GREEN,
        "Patterns & Filtering": C.BLUE,
        "Actions & Formatting": C.YELLOW,
        "BEGIN/END & Aggregation": C.MAGENTA,
        "Arrays & Grouping": C.CYAN,
        "Built-in Functions": C.WHITE,
        "Control Flow": C.BLUE,
        "Real-World Challenges": C.RED,
    }.get(lesson["module"], C.WHITE)

    print(f"\n  {colored(f'[{lesson["module"]}]', module_color, C.BOLD)}  Lesson {idx + 1}/{total}")
    print(f"  {colored(lesson['title'], C.WHITE, C.BOLD)}")
    print(f"  {progress_bar(len(state.lessons_passed), total)}")
    hr()

    print(lesson["explanation"])
    hr()

    if lesson["file"] not in ("*", "."):
        filepath = os.path.join(state.sandbox_dir, lesson["file"])
        print_file_preview(filepath)

    print(f"\n  {colored('TASK:', C.YELLOW, C.BOLD)} {lesson['task']}")
    if lesson["file"] not in ("*", "."):
        print(colored(f"  (working with: {lesson['file']})", C.DIM))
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

    modules = {}
    for i, lesson in enumerate(LESSONS):
        mod = lesson["module"]
        if mod not in modules:
            modules[mod] = []
        modules[mod].append(i)

    module_color = {
        "First Steps": C.GREEN,
        "Patterns & Filtering": C.BLUE,
        "Actions & Formatting": C.YELLOW,
        "BEGIN/END & Aggregation": C.MAGENTA,
        "Arrays & Grouping": C.CYAN,
        "Built-in Functions": C.WHITE,
        "Control Flow": C.BLUE,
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
    print(f"    {colored('s', C.YELLOW, C.BOLD)}tart   — Start/continue lessons")
    print(f"    {colored('j', C.YELLOW, C.BOLD)}ump N  — Jump to lesson N")
    print(f"    {colored('f', C.YELLOW, C.BOLD)}ree    — Free practice mode")
    print(f"    {colored('c', C.YELLOW, C.BOLD)}heat   — AWK cheatsheet")
    print(f"    {colored('q', C.YELLOW, C.BOLD)}uit    — Exit")
    print()


def free_mode(state):
    clear_screen()
    print(colored("\n  FREE PRACTICE MODE", C.CYAN, C.BOLD))
    hr()
    print(f"\n  Sandbox files:")
    for name in sorted(SAMPLE_FILES.keys()):
        filepath = os.path.join(state.sandbox_dir, name)
        lines = sum(1 for _ in open(filepath))
        print(f"    {colored(name, C.GREEN):30s}  ({lines} lines)")

    print(f"""
  Try any awk command! Experiment freely.

  Commands:
    {colored('peek', C.YELLOW)} FILENAME  — Preview a file
    {colored('back', C.YELLOW)}           — Return to menu
    {colored('help', C.YELLOW)}           — Quick awk cheatsheet
""")
    hr()

    while True:
        try:
            cmd = input(colored("\n  awk-sandbox> ", C.CYAN, C.BOLD)).strip()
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

        output, error = run_awk_command(cmd, state.sandbox_dir)
        if error:
            print(colored(f"  {error}", C.RED))
        elif output:
            for line in output.rstrip().split("\n"):
                print(f"  {line}")
        else:
            print(colored("  (no output)", C.DIM))


def show_cheatsheet():
    print(f"""
{colored("  AWK CHEATSHEET", C.YELLOW, C.BOLD)}
{colored("  ══════════════", C.YELLOW)}

  {colored("Structure:", C.BOLD)}
    awk 'pattern {{action}}' file
    awk 'BEGIN {{...}} pattern {{...}} END {{...}}' file

  {colored("Fields:", C.BOLD)}
    $0          Entire line
    $1..$N      Nth field
    $NF         Last field
    $(NF-1)     Second to last field

  {colored("Built-in Variables:", C.BOLD)}
    NR          Current line number
    NF          Number of fields
    FS          Input Field Separator
    OFS         Output Field Separator
    RS          Record Separator
    ORS         Output Record Separator
    FILENAME    Current filename
    RSTART      Start of match (from match())
    RLENGTH     Length of match

  {colored("Flags:", C.BOLD)}
    -F'sep'     Set field separator
    -v var=val  Set variable before execution
    -f file     Read awk program from file

  {colored("Operators:", C.BOLD)}
    ==  !=  <  >  <=  >=    comparison
    &&  ||  !                logical
    ~   !~                   regex match / not match
    +  -  *  /  %  ^        arithmetic
    ++  --  +=  -=  *=      assignment
    ? :                      ternary

  {colored("String Functions:", C.BOLD)}
    length(s)             string length
    substr(s, start, len) substring
    index(s, target)      find position
    split(s, arr, sep)    split into array
    sub(regex, repl, s)   replace first match
    gsub(regex, repl, s)  replace all matches
    match(s, regex)       regex search
    sprintf(fmt, ...)     formatted string
    toupper(s)            to uppercase
    tolower(s)            to lowercase

  {colored("Math Functions:", C.BOLD)}
    int(x)   sin(x)   cos(x)   exp(x)
    log(x)   sqrt(x)  rand()   srand()

  {colored("Control Flow:", C.BOLD)}
    if (cond) {{...}} else {{...}}
    while (cond) {{...}}
    for (init; cond; incr) {{...}}
    for (key in array) {{...}}
    next          skip to next line
    exit          stop processing

  {colored("Patterns:", C.BOLD)}
    /regex/               match regex
    $N ~ /regex/          field matches regex
    $N !~ /regex/         field doesn't match
    expression            any true expression
    pattern1, pattern2    range (from..to)
    BEGIN                 before first line
    END                   after last line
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
   ║      You've completed all AWK lessons!           ║
   ║                                                  ║
   ╚══════════════════════════════════════════════════╝
""", C.GREEN, C.BOLD))

    grade = "S" if score >= total * 10 else "A" if score >= total * 8 else "B" if score >= total * 5 else "C"
    grade_color = {"S": C.YELLOW, "A": C.GREEN, "B": C.BLUE, "C": C.WHITE}[grade]

    print(f"  {colored('Final Score:', C.BOLD)}  {score} / {total * 10} points")
    print(f"  {colored('Grade:', C.BOLD)}        {colored(grade, grade_color, C.BOLD)}")
    print(f"  {colored('Hints Used:', C.BOLD)}   {state.hints_used}")
    print(f"  {colored('Accuracy:', C.BOLD)}     {int(100 * total / max(state.total_attempts, 1))}%")
    print()

    tips = [
        "AWK can read from multiple files: awk '{...}' file1 file2 file3",
        "Use FNR instead of NR for per-file line numbers with multiple files.",
        "GAWK (GNU AWK) adds network I/O, time functions, and more.",
        "AWK one-liners can often replace 50-line Python scripts.",
        "Combine awk with xargs for parallel processing: awk '{print $1}' | xargs -P4 ...",
        "The 'A' in AWK stands for Alfred Aho — co-creator of algorithms you use daily.",
    ]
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

        output, error = run_awk_command(cmd, state.sandbox_dir)
        state.total_attempts += 1
        attempts += 1

        if error:
            print(colored(f"\n  {error}\n", C.RED))
            continue

        if output:
            print(colored("\n  Output:", C.BOLD))
            hr("·")
            for line in output.rstrip().split("\n"):
                print(f"    {line}")
            hr("·")
        else:
            print(colored("\n  (no output)\n", C.DIM))
            continue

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

            elif choice in ("c", "cheat", "cheatsheet"):
                show_cheatsheet()
                input(colored("\n  Press Enter to return to menu...", C.DIM))

            else:
                print(colored("  Unknown command. Try: s, j N, f, c, or q", C.RED))
                input(colored("  Press Enter...", C.DIM))

    finally:
        state.cleanup()
        print(colored("\n  Thanks for learning AWK! Now go process some text.\n", C.CYAN))


if __name__ == "__main__":
    main()
