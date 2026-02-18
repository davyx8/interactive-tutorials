#!/usr/bin/env python3
"""
net-tutor: An interactive CLI tutor for Linux networking tools.
Quiz/knowledge-based — teaches concepts with simulated output and validates answers.
No dependencies required — just Python 3.6+.
"""

import os
import sys
import shutil
import textwrap
import re
import tempfile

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
   ╔══════════════════════════════════════════════════════╗
   ║                                                      ║
   ║   _ __   ___| |_   | |_ _   _| |_ ___  _ __         ║
   ║  | '_ \ / _ \ __|  | __| | | | __/ _ \| '__|        ║
   ║  | | | |  __/ |_   | |_| |_| | || (_) | |           ║
   ║  |_| |_|\___|\__|   \__|\__,_|\__\___/|_|           ║
   ║                                                      ║
   ║       Interactive Linux Networking Tutor              ║
   ╚══════════════════════════════════════════════════════╝
"""
    print(colored(art, C.CYAN, C.BOLD))

# ─── Sandbox file system ──────────────────────────────────────────────────────

# ─── Precomputed strings (backslashes not allowed in f-string exprs <3.12) ──

_JSON_DATA_EXAMPLE = colored("-d '{\"json\":true}'", C.GREEN)
_WRITE_OUT_EXAMPLE = colored('-w "%{http_code}"', C.CYAN)
_NEWLINE_LITERAL = "\\n"

SAMPLE_FILES = {
    "post_data.json": textwrap.dedent("""\
        {"username": "admin", "password": "secret123"}
    """),
    "headers.txt": textwrap.dedent("""\
        Content-Type: application/json
        Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.token
        Accept: application/json
    """),
    "upload.txt": textwrap.dedent("""\
        This is a test file for upload via curl.
        It contains sample data for HTTP POST requests.
    """),
}

# ─── Lessons ──────────────────────────────────────────────────────────────────

LESSONS = [
    # ══════════════════════════════════════════════════════════════════════════
    # Module 1: Network Interfaces (ip/ifconfig)
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "Network Interfaces",
        "title": "Viewing Interfaces with ip",
        "explanation": f"""
{colored("ip addr", C.YELLOW, C.BOLD)} (or {colored("ip a", C.YELLOW, C.BOLD)}) is the modern way to view network interfaces.
It replaces the older {colored("ifconfig", C.DIM)} command.

{colored("Syntax:", C.BOLD)}  ip addr show
         ip a               (shorthand)
         ip link show       (link-layer info only)

Each interface entry shows:
  - Interface name (e.g. eth0, ens33, lo)
  - State (UP/DOWN)
  - MAC address (link/ether)
  - IPv4 address (inet) and IPv6 address (inet6)
  - Subnet mask in CIDR notation (e.g. /24 = 255.255.255.0)
""",
        "simulated_output": textwrap.dedent("""\
            1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000
                link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
                inet 127.0.0.1/8 scope host lo
                   valid_lft forever preferred_lft forever
                inet6 ::1/128 scope host
                   valid_lft forever preferred_lft forever
            2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000
                link/ether 52:54:00:a1:b2:c3 brd ff:ff:ff:ff:ff:ff
                inet 192.168.1.105/24 brd 192.168.1.255 scope global dynamic eth0
                   valid_lft 86399sec preferred_lft 86399sec
                inet6 fe80::5054:ff:fea1:b2c3/64 scope link
                   valid_lft forever preferred_lft forever
            3: docker0: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 1500 qdisc noqueue state DOWN group default
                link/ether 02:42:ac:11:00:01 brd ff:ff:ff:ff:ff:ff
                inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0
                   valid_lft forever preferred_lft forever"""),
        "task": "Looking at the simulated output of 'ip addr show' above, what is the IPv4 address assigned to eth0? (just the IP, no CIDR)",
        "hint": "Look for the 'inet' line under the eth0 interface entry.",
        "check": lambda answer: answer.strip() == "192.168.1.105",
        "answer": "192.168.1.105",
    },
    {
        "module": "Network Interfaces",
        "title": "Understanding ip Output",
        "explanation": f"""
The {colored("ip addr", C.YELLOW, C.BOLD)} output contains a lot of detail. Let's decode key parts:

  {colored("state UP", C.GREEN)}         Interface is active and has carrier signal
  {colored("state DOWN", C.RED)}       Interface is not active
  {colored("link/ether", C.CYAN)}       MAC (hardware) address
  {colored("inet X.X.X.X/N", C.CYAN)}   IPv4 address with CIDR subnet mask
  {colored("brd X.X.X.X", C.CYAN)}      Broadcast address
  {colored("scope global", C.CYAN)}      Routable address (vs 'host' or 'link')
  {colored("dynamic", C.CYAN)}           Address assigned via DHCP

The {colored("/24", C.YELLOW)} after an IP means the first 24 bits are the network portion.
  /24 = 255.255.255.0 (256 addresses, 254 usable hosts)
  /16 = 255.255.0.0   (65536 addresses)
  /8  = 255.0.0.0     (16 million addresses)
""",
        "simulated_output": textwrap.dedent("""\
            1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000
                link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
                inet 127.0.0.1/8 scope host lo
                   valid_lft forever preferred_lft forever
            2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000
                link/ether 52:54:00:a1:b2:c3 brd ff:ff:ff:ff:ff:ff
                inet 192.168.1.105/24 brd 192.168.1.255 scope global dynamic eth0
                   valid_lft 86399sec preferred_lft 86399sec
            3: docker0: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 1500 qdisc noqueue state DOWN group default
                link/ether 02:42:ac:11:00:01 brd ff:ff:ff:ff:ff:ff
                inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0
                   valid_lft forever preferred_lft forever"""),
        "task": "What is the MAC address of eth0? (format: xx:xx:xx:xx:xx:xx)",
        "hint": "Look for 'link/ether' under the eth0 section.",
        "check": lambda answer: answer.strip().lower() == "52:54:00:a1:b2:c3",
        "answer": "52:54:00:a1:b2:c3",
    },
    {
        "module": "Network Interfaces",
        "title": "Identifying the Default Gateway",
        "explanation": f"""
The {colored("ip route", C.YELLOW, C.BOLD)} command (or {colored("ip r", C.YELLOW, C.BOLD)}) shows the routing table.

The {colored("default", C.GREEN, C.BOLD)} route is your gateway — the router that forwards traffic
to the outside world when no more specific route matches.

{colored("Syntax:", C.BOLD)}  ip route show
         ip r               (shorthand)

Key route types:
  {colored("default via X.X.X.X", C.CYAN)}    Default gateway
  {colored("X.X.X.X/N dev ethN", C.CYAN)}     Directly connected network
  {colored("proto kernel", C.CYAN)}            Route added by kernel (automatic)
  {colored("scope link", C.CYAN)}              Only valid on this link/segment
""",
        "simulated_output": textwrap.dedent("""\
            default via 192.168.1.1 dev eth0 proto dhcp metric 100
            172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1 linkdown
            192.168.1.0/24 dev eth0 proto kernel scope link src 192.168.1.105 metric 100"""),
        "task": "From the ip route output above, what is the default gateway IP address?",
        "hint": "Look at the 'default via' line — the IP right after 'via' is the gateway.",
        "check": lambda answer: answer.strip() == "192.168.1.1",
        "answer": "192.168.1.1",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module 2: Connections & Ports (ss/netstat)
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "Connections & Ports",
        "title": "Listing Listening Ports with ss",
        "explanation": f"""
{colored("ss", C.YELLOW, C.BOLD)} (socket statistics) is the modern replacement for {colored("netstat", C.DIM)}.
It shows active connections, listening ports, and socket details.

{colored("Key flags:", C.BOLD)}
  {colored("-t", C.YELLOW)}    TCP sockets
  {colored("-u", C.YELLOW)}    UDP sockets
  {colored("-l", C.YELLOW)}    Listening sockets only
  {colored("-n", C.YELLOW)}    Show numbers instead of resolving names
  {colored("-p", C.YELLOW)}    Show process using the socket
  {colored("-a", C.YELLOW)}    Show all sockets (listening + established)

Common combos:
  {colored("ss -tlnp", C.GREEN)}   TCP listening ports with process info (numeric)
  {colored("ss -tunlp", C.GREEN)}  All listening TCP/UDP with process info

The equivalent {colored("netstat", C.DIM)} command would be: netstat -tlnp
""",
        "simulated_output": textwrap.dedent("""\
            State   Recv-Q  Send-Q  Local Address:Port   Peer Address:Port  Process
            LISTEN  0       128     0.0.0.0:22            0.0.0.0:*          users:(("sshd",pid=1234,fd=3))
            LISTEN  0       511     0.0.0.0:80            0.0.0.0:*          users:(("nginx",pid=5678,fd=6))
            LISTEN  0       511     0.0.0.0:443           0.0.0.0:*          users:(("nginx",pid=5678,fd=7))
            LISTEN  0       128     127.0.0.1:5432        0.0.0.0:*          users:(("postgres",pid=2345,fd=5))
            LISTEN  0       128     127.0.0.1:6379        0.0.0.0:*          users:(("redis-server",pid=3456,fd=6))
            LISTEN  0       128     0.0.0.0:3306          0.0.0.0:*          users:(("mysqld",pid=4567,fd=22))"""),
        "task": "What command would you use to list all TCP listening ports with process info in numeric format?",
        "hint": "Combine the flags for TCP (-t), listening (-l), numeric (-n), and process (-p).",
        "check": lambda answer: (
            "ss" in answer.lower()
            and "t" in answer
            and "l" in answer
            and "n" in answer
            and "p" in answer
        ),
        "answer": "ss -tlnp",
    },
    {
        "module": "Connections & Ports",
        "title": "Finding What Uses a Port",
        "explanation": f"""
Need to know what process is listening on a specific port? Use {colored("ss", C.YELLOW, C.BOLD)}
with the {colored("sport", C.GREEN)} (source port) filter.

{colored("Syntax:", C.BOLD)}
  ss -tlnp sport = :PORT
  ss -tlnp '( sport = :80 )'

You can also use:
  {colored("ss -tlnp | grep :80", C.GREEN)}        Pipe to grep
  {colored("lsof -i :80", C.GREEN)}                 Alternative tool
  {colored("fuser 80/tcp", C.GREEN)}                Another alternative

With netstat:
  {colored("netstat -tlnp | grep :80", C.GREEN)}
""",
        "simulated_output": textwrap.dedent("""\
            State   Recv-Q  Send-Q  Local Address:Port   Peer Address:Port  Process
            LISTEN  0       128     0.0.0.0:22            0.0.0.0:*          users:(("sshd",pid=1234,fd=3))
            LISTEN  0       511     0.0.0.0:80            0.0.0.0:*          users:(("nginx",pid=5678,fd=6))
            LISTEN  0       511     0.0.0.0:443           0.0.0.0:*          users:(("nginx",pid=5678,fd=7))
            LISTEN  0       128     127.0.0.1:5432        0.0.0.0:*          users:(("postgres",pid=2345,fd=5))
            LISTEN  0       128     127.0.0.1:6379        0.0.0.0:*          users:(("redis-server",pid=3456,fd=6))
            LISTEN  0       128     0.0.0.0:3306          0.0.0.0:*          users:(("mysqld",pid=4567,fd=22))"""),
        "task": "Looking at the output above, which process (name only) is using port 3306?",
        "hint": "Find the line with :3306 and look at the process name in parentheses.",
        "check": lambda answer: "mysqld" in answer.strip().lower(),
        "answer": "mysqld",
    },
    {
        "module": "Connections & Ports",
        "title": "TCP Connection States",
        "explanation": f"""
TCP connections move through various {colored("states", C.BOLD)}. The {colored("ss -ta", C.YELLOW, C.BOLD)} command
(or {colored("ss -tan", C.YELLOW)}) shows all TCP sockets with their states.

{colored("Key TCP states:", C.BOLD)}
  {colored("LISTEN", C.GREEN)}        Waiting for incoming connections
  {colored("ESTABLISHED", C.CYAN)}    Active connection, data can flow
  {colored("TIME-WAIT", C.YELLOW)}     Connection closed, waiting to ensure no stale packets
  {colored("CLOSE-WAIT", C.RED)}     Remote side closed, waiting for local close
  {colored("SYN-SENT", C.YELLOW)}      Connection request sent, waiting for response
  {colored("SYN-RECV", C.YELLOW)}      Connection request received, waiting for ACK
  {colored("FIN-WAIT-1", C.YELLOW)}    Local close initiated
  {colored("FIN-WAIT-2", C.YELLOW)}    Local close ACK received, waiting for remote close

A lot of {colored("TIME-WAIT", C.YELLOW)} connections is normal for busy web servers.
Too many {colored("CLOSE-WAIT", C.RED)} may indicate a bug (application not closing sockets).
""",
        "simulated_output": textwrap.dedent("""\
            State        Recv-Q  Send-Q  Local Address:Port     Peer Address:Port
            LISTEN       0       128     0.0.0.0:80              0.0.0.0:*
            LISTEN       0       128     0.0.0.0:443             0.0.0.0:*
            ESTAB        0       0       192.168.1.105:443       203.0.113.15:52341
            ESTAB        0       0       192.168.1.105:443       198.51.100.22:48872
            ESTAB        0       36      192.168.1.105:22        10.0.0.50:61234
            TIME-WAIT    0       0       192.168.1.105:80        203.0.113.15:52340
            TIME-WAIT    0       0       192.168.1.105:80        198.51.100.44:39221
            TIME-WAIT    0       0       192.168.1.105:443       172.16.5.10:44112
            CLOSE-WAIT   0       0       192.168.1.105:45678     10.0.0.100:3306
            CLOSE-WAIT   0       0       192.168.1.105:45679     10.0.0.100:3306"""),
        "task": "How many ESTABLISHED connections are shown in the output above? (just the number)",
        "hint": "Count the lines that start with 'ESTAB'.",
        "check": lambda answer: answer.strip() == "3",
        "answer": "3",
    },
    {
        "module": "Connections & Ports",
        "title": "Filtering by Protocol",
        "explanation": f"""
You can filter {colored("ss", C.YELLOW, C.BOLD)} output by protocol and state:

{colored("By protocol:", C.BOLD)}
  {colored("ss -t", C.GREEN)}   TCP only
  {colored("ss -u", C.GREEN)}   UDP only
  {colored("ss -x", C.GREEN)}   Unix domain sockets
  {colored("ss -w", C.GREEN)}   RAW sockets

{colored("By state:", C.BOLD)}
  {colored("ss state established", C.GREEN)}    Only established connections
  {colored("ss state listening", C.GREEN)}      Only listening
  {colored("ss state time-wait", C.GREEN)}      Only TIME-WAIT
  {colored("ss state connected", C.GREEN)}      All non-listening

{colored("By address:", C.BOLD)}
  {colored("ss dst 203.0.113.15", C.GREEN)}          Filter by destination
  {colored("ss src 192.168.1.105", C.GREEN)}         Filter by source
  {colored("ss sport = :443", C.GREEN)}              Filter by source port

Combine filters:
  {colored("ss -tn state established sport = :443", C.GREEN)}
""",
        "simulated_output": textwrap.dedent("""\
            Netid  State   Recv-Q  Send-Q  Local Address:Port   Peer Address:Port   Process
            udp    UNCONN  0       0       0.0.0.0:68            0.0.0.0:*           users:(("dhclient",pid=890,fd=6))
            udp    UNCONN  0       0       127.0.0.53:53         0.0.0.0:*           users:(("systemd-resolve",pid=567,fd=12))
            udp    UNCONN  0       0       0.0.0.0:5353          0.0.0.0:*           users:(("avahi-daemon",pid=678,fd=12))
            tcp    LISTEN  0       128     0.0.0.0:22            0.0.0.0:*           users:(("sshd",pid=1234,fd=3))
            tcp    LISTEN  0       511     0.0.0.0:80            0.0.0.0:*           users:(("nginx",pid=5678,fd=6))
            tcp    LISTEN  0       128     127.0.0.53:53         0.0.0.0:*           users:(("systemd-resolve",pid=567,fd=13))"""),
        "task": "What command shows both TCP and UDP listening sockets with process info in numeric form?",
        "hint": "You need -t (TCP), -u (UDP), -l (listening), -n (numeric), -p (process).",
        "check": lambda answer: (
            "ss" in answer.lower()
            and "t" in answer
            and "u" in answer
            and "l" in answer
            and "n" in answer
            and "p" in answer
        ),
        "answer": "ss -tunlp",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module 3: DNS (dig/nslookup)
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "DNS Lookups",
        "title": "Basic DNS Lookup with dig",
        "explanation": f"""
{colored("dig", C.YELLOW, C.BOLD)} (Domain Information Groper) queries DNS servers.
It is the go-to tool for DNS troubleshooting.

{colored("Syntax:", C.BOLD)}  dig DOMAIN
         dig @SERVER DOMAIN    (query a specific DNS server)

The {colored("ANSWER SECTION", C.GREEN)} shows the actual DNS records returned.
The {colored("QUESTION SECTION", C.CYAN)} shows what was asked.

{colored("nslookup", C.DIM)} is the older, simpler alternative:
  nslookup example.com
  nslookup example.com 8.8.8.8    (query Google DNS)
""",
        "simulated_output": textwrap.dedent("""\
            ; <<>> DiG 9.18.18 <<>> example.com
            ;; global options: +cmd
            ;; Got answer:
            ;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 45678
            ;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1

            ;; OPT PSEUDOSECTION:
            ; EDNS: version: 0, flags:; udp: 512
            ;; QUESTION SECTION:
            ;example.com.                   IN      A

            ;; ANSWER SECTION:
            example.com.            86400   IN      A       93.184.216.34

            ;; Query time: 23 msec
            ;; SERVER: 192.168.1.1#53(192.168.1.1) (UDP)
            ;; WHEN: Mon Jan 15 10:30:00 UTC 2024
            ;; MSG SIZE  rcvd: 56"""),
        "task": "What is the IP address that example.com resolves to according to the ANSWER SECTION?",
        "hint": "Look at the ANSWER SECTION — the IP address is at the end of the line.",
        "check": lambda answer: answer.strip() == "93.184.216.34",
        "answer": "93.184.216.34",
    },
    {
        "module": "DNS Lookups",
        "title": "DNS Record Types (A, MX, NS, CNAME)",
        "explanation": f"""
DNS has many {colored("record types", C.BOLD)}. Query specific types with dig:

  {colored("dig example.com A", C.GREEN)}       IPv4 address (default)
  {colored("dig example.com AAAA", C.GREEN)}    IPv6 address
  {colored("dig example.com MX", C.GREEN)}      Mail exchange servers
  {colored("dig example.com NS", C.GREEN)}      Name servers
  {colored("dig example.com CNAME", C.GREEN)}   Canonical name (alias)
  {colored("dig example.com TXT", C.GREEN)}     Text records (SPF, DKIM, etc.)
  {colored("dig example.com SOA", C.GREEN)}     Start of Authority
  {colored("dig example.com ANY", C.GREEN)}     All records (often blocked)

{colored("MX records", C.CYAN)} have a {colored("priority", C.BOLD)} number — lower is preferred.
  10 mail1.example.com.     (preferred)
  20 mail2.example.com.     (backup)
""",
        "simulated_output": textwrap.dedent("""\
            ;; QUESTION SECTION:
            ;example.com.                   IN      MX

            ;; ANSWER SECTION:
            example.com.            3600    IN      MX      10 mail1.example.com.
            example.com.            3600    IN      MX      20 mail2.example.com.
            example.com.            3600    IN      MX      30 mail3.example.com."""),
        "task": "Based on the MX query output above, which mail server has the highest priority (will be tried first)?",
        "hint": "Lower MX priority numbers mean higher priority. Which server has priority 10?",
        "check": lambda answer: "mail1" in answer.strip().lower(),
        "answer": "mail1.example.com",
    },
    {
        "module": "DNS Lookups",
        "title": "Reverse DNS Lookups",
        "explanation": f"""
{colored("Reverse DNS", C.BOLD)} maps an IP address back to a hostname using PTR records.

{colored("Syntax:", C.BOLD)}
  {colored("dig -x 93.184.216.34", C.GREEN)}         Reverse lookup with dig
  {colored("nslookup 93.184.216.34", C.GREEN)}       Reverse lookup with nslookup
  {colored("host 93.184.216.34", C.GREEN)}            Simplest reverse lookup

How it works: The IP is reversed and appended to {colored("in-addr.arpa", C.CYAN)}
  93.184.216.34 becomes 34.216.184.93.in-addr.arpa

This is useful for:
  - Verifying that an IP belongs to who it claims to be
  - Email server authentication (SPF/rDNS checks)
  - Log analysis (resolving IPs to hostnames)
""",
        "simulated_output": textwrap.dedent("""\
            ; <<>> DiG 9.18.18 <<>> -x 93.184.216.34
            ;; global options: +cmd
            ;; Got answer:
            ;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 12345
            ;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1

            ;; QUESTION SECTION:
            ;34.216.184.93.in-addr.arpa.    IN      PTR

            ;; ANSWER SECTION:
            34.216.184.93.in-addr.arpa. 86400 IN    PTR     web-server-01.example.com.

            ;; Query time: 45 msec
            ;; SERVER: 192.168.1.1#53(192.168.1.1) (UDP)"""),
        "task": "What command would you use to perform a reverse DNS lookup on the IP 8.8.8.8 using dig?",
        "hint": "Use the -x flag with dig for reverse lookups.",
        "check": lambda answer: "dig" in answer.lower() and "-x" in answer and "8.8.8.8" in answer,
        "answer": "dig -x 8.8.8.8",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module 4: HTTP & curl
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "HTTP & curl",
        "title": "Basic GET Request with curl",
        "explanation": f"""
{colored("curl", C.YELLOW, C.BOLD)} transfers data from or to a server using supported protocols
(HTTP, HTTPS, FTP, etc.). By default it performs a GET request.

{colored("Syntax:", C.BOLD)}  curl URL
         curl -s URL          (silent — no progress bar)
         curl -v URL          (verbose — show headers)
         curl -o FILE URL     (save output to file)
         curl -O URL          (save with remote filename)

{colored("Useful flags:", C.BOLD)}
  {colored("-s", C.YELLOW)}  Silent mode (suppress progress meter)
  {colored("-v", C.YELLOW)}  Verbose (show request/response headers)
  {colored("-I", C.YELLOW)}  HEAD request (headers only, no body)
  {colored("-k", C.YELLOW)}  Allow insecure SSL connections
""",
        "simulated_output": textwrap.dedent("""\
            $ curl -v https://api.example.com/status
            *   Trying 93.184.216.34:443...
            * Connected to api.example.com (93.184.216.34) port 443
            * SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384
            > GET /status HTTP/2
            > Host: api.example.com
            > User-Agent: curl/8.4.0
            > Accept: */*
            >
            < HTTP/2 200
            < content-type: application/json
            < date: Mon, 15 Jan 2024 10:30:00 GMT
            < x-request-id: abc-123-def
            <
            {"status": "healthy", "uptime": 86400, "version": "2.1.0"}"""),
        "task": "In the verbose curl output above, what HTTP status code was returned by the server?",
        "hint": "Look for the line starting with '< HTTP/2' — the number after is the status.",
        "check": lambda answer: answer.strip() == "200",
        "answer": "200",
    },
    {
        "module": "HTTP & curl",
        "title": "POST Requests with curl",
        "explanation": f"""
{colored("curl -X POST", C.YELLOW, C.BOLD)} sends data to a server. You can include a body with {colored("-d", C.YELLOW)}.

{colored("Syntax:", C.BOLD)}
  curl -X POST -d 'data' URL
  curl -X POST -d '{{"key":"val"}}' -H 'Content-Type: application/json' URL

{colored("Ways to send data:", C.BOLD)}
  {colored("-d 'key=value'", C.GREEN)}                    Form data
  {_JSON_DATA_EXAMPLE}               JSON string
  {colored("-d @file.json", C.GREEN)}                     Read from file
  {colored("--data-urlencode 'q=hello world'", C.GREEN)}  Auto URL-encode

{colored("Note:", C.BOLD)} -d automatically sets the method to POST, so -X POST is optional.
Also, -d sets Content-Type to application/x-www-form-urlencoded by default.
For JSON, always add: {colored("-H 'Content-Type: application/json'", C.CYAN)}
""",
        "simulated_output": textwrap.dedent("""\
            $ curl -s -X POST -H 'Content-Type: application/json' \\
                -d '{"username":"admin","password":"secret123"}' \\
                https://api.example.com/login
            {
              "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload.signature",
              "expires_in": 3600,
              "user": {
                "id": 1,
                "username": "admin",
                "role": "administrator"
              }
            }"""),
        "task": "Write a curl command to POST JSON data '{\"name\":\"test\"}' to https://api.example.com/items with the correct Content-Type header.",
        "hint": "You need -X POST (or just -d), -H 'Content-Type: application/json', and -d with the JSON.",
        "check": lambda answer: (
            "curl" in answer.lower()
            and "application/json" in answer
            and "-d" in answer
            and "api.example.com/items" in answer
        ),
        "answer": "curl -X POST -H 'Content-Type: application/json' -d '{\"name\":\"test\"}' https://api.example.com/items",
    },
    {
        "module": "HTTP & curl",
        "title": "Custom Headers and Following Redirects",
        "explanation": f"""
{colored("Custom Headers (-H):", C.BOLD)}
  {colored("curl -H 'Authorization: Bearer TOKEN' URL", C.GREEN)}
  {colored("curl -H 'Accept: text/html' -H 'X-Custom: value' URL", C.GREEN)}

You can pass multiple -H flags for multiple headers.

{colored("Following Redirects (-L):", C.BOLD)}
By default, curl does NOT follow HTTP redirects (301, 302, etc.).
Use {colored("-L", C.YELLOW, C.BOLD)} to follow them:

  {colored("curl -L http://example.com", C.GREEN)}     Follow redirects (e.g. http -> https)
  {colored("curl -L --max-redirs 5 URL", C.GREEN)}     Limit redirect hops

Without -L, a redirect returns the 3xx response with a Location header.
With -L, curl automatically fetches the new URL.
""",
        "simulated_output": textwrap.dedent("""\
            $ curl -I http://github.com
            HTTP/1.1 301 Moved Permanently
            Content-Length: 0
            Location: https://github.com/

            $ curl -I -L http://github.com
            HTTP/1.1 301 Moved Permanently
            Content-Length: 0
            Location: https://github.com/

            HTTP/2 200
            server: GitHub.com
            content-type: text/html; charset=utf-8
            x-request-id: ABC1-DEF2-GHI3"""),
        "task": "What flag would you add to curl to make it follow HTTP redirects?",
        "hint": "It is a single uppercase letter flag.",
        "check": lambda answer: answer.strip().lstrip("-").upper() == "L" or answer.strip() == "-L",
        "answer": "-L",
    },
    {
        "module": "HTTP & curl",
        "title": "Checking HTTP Status Codes",
        "explanation": f"""
Sometimes you only want the {colored("HTTP status code", C.BOLD)}, not the response body.
Use {colored("-w", C.YELLOW)} (write-out) with format variables:

{colored("Syntax:", C.BOLD)}
  curl -o /dev/null -s -w "%{{http_code}}" URL

{colored("Breakdown:", C.BOLD)}
  {colored("-o /dev/null", C.CYAN)}       Discard the response body
  {colored("-s", C.CYAN)}                 Silent (no progress bar)
  {_WRITE_OUT_EXAMPLE}  Print just the status code

Other useful -w variables:
  {colored("%{{time_total}}", C.GREEN)}       Total time in seconds
  {colored("%{{time_connect}}", C.GREEN)}     Time to connect
  {colored("%{{size_download}}", C.GREEN)}    Download size in bytes
  {colored("%{{url_effective}}", C.GREEN)}    Final URL after redirects
  {colored("%{{content_type}}", C.GREEN)}     Content-Type header value

You can combine: -w "Code: %{{http_code}}, Time: %{{time_total}}s{_NEWLINE_LITERAL}"
""",
        "simulated_output": textwrap.dedent("""\
            $ curl -o /dev/null -s -w "%{http_code}" https://api.example.com/health
            200
            $ curl -o /dev/null -s -w "%{http_code}" https://api.example.com/missing
            404
            $ curl -o /dev/null -s -w "%{http_code}" https://api.example.com/admin
            403
            $ curl -o /dev/null -s -w "Code: %{http_code}, Time: %{time_total}s\\n" https://api.example.com/slow
            Code: 200, Time: 2.345s"""),
        "task": "Write the curl command to get ONLY the HTTP status code from https://example.com (discard body, silent mode).",
        "hint": "Use -o /dev/null to discard body, -s for silent, and -w with the http_code variable.",
        "check": lambda answer: (
            "curl" in answer.lower()
            and "-o" in answer
            and "/dev/null" in answer
            and "-s" in answer
            and "-w" in answer
            and "http_code" in answer
        ),
        "answer": 'curl -o /dev/null -s -w "%{http_code}" https://example.com',
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module 5: netcat (nc)
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "Netcat (nc)",
        "title": "Port Scanning with nc",
        "explanation": f"""
{colored("netcat (nc)", C.YELLOW, C.BOLD)} is the "Swiss army knife" of networking.
It reads and writes data across network connections using TCP or UDP.

{colored("Port scanning:", C.BOLD)}
  {colored("nc -zv HOST PORT", C.GREEN)}              Test single port
  {colored("nc -zv HOST PORT_START-PORT_END", C.GREEN)} Scan port range

{colored("Key flags:", C.BOLD)}
  {colored("-z", C.YELLOW)}   Zero-I/O mode (scanning — don't send data)
  {colored("-v", C.YELLOW)}   Verbose (show connection status)
  {colored("-w N", C.YELLOW)}  Timeout after N seconds
  {colored("-u", C.YELLOW)}   Use UDP instead of TCP

The scan output shows whether each port is {colored("open", C.GREEN)} or
{colored("refused", C.RED)} (closed).

{colored("Note:", C.DIM)} For serious port scanning, nmap is much more capable.
nc is great for quick one-off checks.
""",
        "simulated_output": textwrap.dedent("""\
            $ nc -zv 192.168.1.10 20-25
            nc: connect to 192.168.1.10 port 20 (tcp) failed: Connection refused
            nc: connect to 192.168.1.10 port 21 (tcp) failed: Connection refused
            Connection to 192.168.1.10 22 port [tcp/ssh] succeeded!
            nc: connect to 192.168.1.10 port 23 (tcp) failed: Connection refused
            nc: connect to 192.168.1.10 port 24 (tcp) failed: Connection refused
            nc: connect to 192.168.1.10 port 25 (tcp) failed: Connection refused"""),
        "task": "Based on the port scan output above, which port is open on 192.168.1.10?",
        "hint": "Look for the line that says 'succeeded!' — what port number is it?",
        "check": lambda answer: answer.strip() == "22",
        "answer": "22",
    },
    {
        "module": "Netcat (nc)",
        "title": "Banner Grabbing with nc",
        "explanation": f"""
{colored("Banner grabbing", C.BOLD)} means connecting to a port and reading the initial
response — many services announce themselves with a banner.

{colored("Syntax:", C.BOLD)}
  {colored("nc -v HOST PORT", C.GREEN)}         Connect and see the banner
  {colored("echo '' | nc -w 3 HOST PORT", C.GREEN)}  Send empty line, timeout 3s

Common services with banners:
  {colored("Port 21", C.CYAN)}   FTP     — "220 Welcome to FTP server"
  {colored("Port 22", C.CYAN)}   SSH     — "SSH-2.0-OpenSSH_8.9p1"
  {colored("Port 25", C.CYAN)}   SMTP    — "220 mail.example.com ESMTP"
  {colored("Port 80", C.CYAN)}   HTTP    — (send GET / HTTP/1.0 first)
  {colored("Port 3306", C.CYAN)} MySQL   — version string

This reveals software versions, which is useful for:
  - Inventory / auditing
  - Finding outdated/vulnerable versions
  - Verifying expected services are running
""",
        "simulated_output": textwrap.dedent("""\
            $ nc -v 192.168.1.10 22
            Connection to 192.168.1.10 22 port [tcp/ssh] succeeded!
            SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.4

            $ nc -v 192.168.1.10 21
            Connection to 192.168.1.10 21 port [tcp/ftp] succeeded!
            220 (vsFTPd 3.0.5)

            $ nc -v 192.168.1.10 25
            Connection to 192.168.1.10 25 port [tcp/smtp] succeeded!
            220 mail.example.com ESMTP Postfix (Ubuntu)"""),
        "task": "From the banner grab output above, what version of OpenSSH is running on port 22?",
        "hint": "Look at the SSH banner line — the version string follows 'OpenSSH_'.",
        "check": lambda answer: "8.9" in answer.strip(),
        "answer": "8.9p1",
    },
    {
        "module": "Netcat (nc)",
        "title": "Simple Client/Server with nc",
        "explanation": f"""
{colored("nc", C.YELLOW, C.BOLD)} can set up a quick client/server to transfer data:

{colored("Listener (server) side:", C.BOLD)}
  {colored("nc -l -p 4444", C.GREEN)}                  Listen on port 4444
  {colored("nc -l -p 4444 > received.txt", C.GREEN)}   Receive data to a file

{colored("Client (sender) side:", C.BOLD)}
  {colored("nc HOST 4444", C.GREEN)}                    Connect to port 4444
  {colored("nc HOST 4444 < file.txt", C.GREEN)}         Send file contents
  {colored("echo 'hello' | nc HOST 4444", C.GREEN)}     Send a string

{colored("Use cases:", C.BOLD)}
  - Quick file transfer between machines (no scp/sftp needed)
  - Testing if a firewall allows traffic on a port
  - Simple chat between two terminals
  - Debugging protocols by hand

{colored("Important flags for listener:", C.BOLD)}
  {colored("-l", C.YELLOW)}     Listen mode
  {colored("-p", C.YELLOW)}     Port to listen on
  {colored("-k", C.YELLOW)}     Keep listening after client disconnects
""",
        "simulated_output": textwrap.dedent("""\
            # Terminal 1 (server - 192.168.1.10):
            $ nc -l -p 9999
            Hello from the client!
            This is a test message.

            # Terminal 2 (client - 192.168.1.20):
            $ nc 192.168.1.10 9999
            Hello from the client!
            This is a test message.
            ^C"""),
        "task": "Write the nc command to start a listener on port 8080.",
        "hint": "Use -l for listen mode and -p to specify the port.",
        "check": lambda answer: (
            "nc" in answer.lower()
            and "-l" in answer
            and "8080" in answer
        ),
        "answer": "nc -l -p 8080",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module 6: Packet Analysis (tcpdump basics)
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "Packet Analysis",
        "title": "tcpdump Capture Syntax",
        "explanation": f"""
{colored("tcpdump", C.YELLOW, C.BOLD)} captures and displays network packets. It requires
root/sudo privileges.

{colored("Basic syntax:", C.BOLD)}
  {colored("sudo tcpdump", C.GREEN)}                          Capture all traffic
  {colored("sudo tcpdump -i eth0", C.GREEN)}                  Capture on specific interface
  {colored("sudo tcpdump -c 10", C.GREEN)}                    Capture only 10 packets
  {colored("sudo tcpdump -w capture.pcap", C.GREEN)}          Write to file
  {colored("sudo tcpdump -r capture.pcap", C.GREEN)}          Read from file

{colored("Common filters:", C.BOLD)}
  {colored("tcpdump host 192.168.1.1", C.GREEN)}              Traffic to/from host
  {colored("tcpdump port 80", C.GREEN)}                       Traffic on port 80
  {colored("tcpdump src 10.0.0.1", C.GREEN)}                  Traffic from source
  {colored("tcpdump dst 10.0.0.1", C.GREEN)}                  Traffic to destination
  {colored("tcpdump tcp", C.GREEN)}                            TCP traffic only
  {colored("tcpdump udp", C.GREEN)}                            UDP traffic only
  {colored("tcpdump 'port 80 and host 10.0.0.1'", C.GREEN)}  Combined filter

{colored("Key flags:", C.BOLD)}
  {colored("-n", C.YELLOW)}    Don't resolve hostnames (numeric)
  {colored("-nn", C.YELLOW)}   Don't resolve hostnames or port names
  {colored("-X", C.YELLOW)}    Show packet contents in hex and ASCII
  {colored("-A", C.YELLOW)}    Show packet contents in ASCII only
  {colored("-v/-vv/-vvv", C.YELLOW)}  Increasing verbosity
""",
        "simulated_output": textwrap.dedent("""\
            $ sudo tcpdump -i eth0 -nn -c 5 port 80
            tcpdump: verbose output suppressed, use -v[v]... for full protocol decode
            listening on eth0, link-type EN10MB (Ethernet), snapshot length 262144 bytes
            10:30:01.123456 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [S], seq 1234567890, win 64240, length 0
            10:30:01.156789 IP 93.184.216.34.80 > 192.168.1.105.48372: Flags [S.], seq 987654321, ack 1234567891, win 65535, length 0
            10:30:01.156800 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [.], ack 1, win 502, length 0
            10:30:01.157000 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [P.], seq 1:75, ack 1, win 502, length 74: HTTP: GET / HTTP/1.1
            10:30:01.190000 IP 93.184.216.34.80 > 192.168.1.105.48372: Flags [.], ack 75, win 65535, length 0
            5 packets captured"""),
        "task": "Write a tcpdump command to capture traffic on interface eth0, port 443, numeric output, limited to 20 packets.",
        "hint": "Combine -i eth0, -nn (numeric), -c 20 (count), and port 443 as a filter.",
        "check": lambda answer: (
            "tcpdump" in answer.lower()
            and "eth0" in answer
            and "443" in answer
            and ("-c" in answer or "-c20" in answer)
            and ("-n" in answer)
        ),
        "answer": "sudo tcpdump -i eth0 -nn -c 20 port 443",
    },
    {
        "module": "Packet Analysis",
        "title": "Reading tcpdump Output",
        "explanation": f"""
Each tcpdump line follows this format:
{colored("TIMESTAMP  PROTO  SRC.PORT > DST.PORT: FLAGS, seq, ack, win, length", C.CYAN)}

{colored("TCP Flags (in brackets):", C.BOLD)}
  {colored("[S]", C.GREEN)}    SYN       — Connection start (1st of 3-way handshake)
  {colored("[S.]", C.GREEN)}   SYN-ACK   — Connection accepted (2nd of handshake)
  {colored("[.]", C.GREEN)}    ACK       — Acknowledgment (3rd of handshake, or data ACK)
  {colored("[P.]", C.GREEN)}   PSH-ACK   — Push data (actual payload)
  {colored("[F.]", C.GREEN)}   FIN-ACK   — Connection close request
  {colored("[R.]", C.GREEN)}   RST-ACK   — Connection reset (abrupt close)

{colored("The TCP 3-way handshake:", C.BOLD)}
  1. Client -> Server:  {colored("[S]", C.GREEN)}    SYN
  2. Server -> Client:  {colored("[S.]", C.GREEN)}   SYN-ACK
  3. Client -> Server:  {colored("[.]", C.GREEN)}    ACK

After the handshake, data flows with {colored("[P.]", C.GREEN)} flags.
""",
        "simulated_output": textwrap.dedent("""\
            10:30:01.123456 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [S], seq 1234567890, win 64240, length 0
            10:30:01.156789 IP 93.184.216.34.80 > 192.168.1.105.48372: Flags [S.], seq 987654321, ack 1234567891, win 65535, length 0
            10:30:01.156800 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [.], ack 1, win 502, length 0
            10:30:01.157000 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [P.], seq 1:75, ack 1, win 502, length 74: HTTP: GET / HTTP/1.1
            10:30:01.190000 IP 93.184.216.34.80 > 192.168.1.105.48372: Flags [P.], seq 1:1461, ack 75, win 65535, length 1460: HTTP: HTTP/1.1 200 OK
            10:30:01.190100 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [.], ack 1461, win 501, length 0
            10:30:01.200000 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [F.], seq 75, ack 1461, win 501, length 0
            10:30:01.230000 IP 93.184.216.34.80 > 192.168.1.105.48372: Flags [F.], seq 1461, ack 76, win 65535, length 0
            10:30:01.230100 IP 192.168.1.105.48372 > 93.184.216.34.80: Flags [.], ack 1462, win 501, length 0"""),
        "task": "In the tcpdump output above, what IP address is the CLIENT connecting from? (the one that initiates the SYN)",
        "hint": "The first packet with [S] flag is the SYN — the source IP is the client.",
        "check": lambda answer: answer.strip() == "192.168.1.105",
        "answer": "192.168.1.105",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module 7: Firewall & Security
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "Firewall & Security",
        "title": "iptables Chain Concepts",
        "explanation": f"""
{colored("iptables", C.YELLOW, C.BOLD)} is the classic Linux firewall tool. It organizes rules
into {colored("chains", C.BOLD)} within {colored("tables", C.BOLD)}.

{colored("The three default chains (filter table):", C.BOLD)}
  {colored("INPUT", C.GREEN)}     Rules for incoming traffic (to this machine)
  {colored("OUTPUT", C.GREEN)}    Rules for outgoing traffic (from this machine)
  {colored("FORWARD", C.GREEN)}   Rules for traffic passing through (routing)

{colored("Each rule has a target (action):", C.BOLD)}
  {colored("ACCEPT", C.GREEN)}    Allow the packet
  {colored("DROP", C.RED)}      Silently discard the packet
  {colored("REJECT", C.YELLOW)}    Discard and send error back to sender
  {colored("LOG", C.CYAN)}       Log the packet, then continue to next rule

{colored("Common commands:", C.BOLD)}
  {colored("iptables -L", C.GREEN)}                 List all rules
  {colored("iptables -L -n -v", C.GREEN)}           List with numeric addresses, verbose
  {colored("iptables -A INPUT ...", C.GREEN)}        Append rule to INPUT chain
  {colored("iptables -I INPUT 1 ...", C.GREEN)}      Insert rule at position 1
  {colored("iptables -D INPUT 3", C.GREEN)}          Delete rule 3 from INPUT
  {colored("iptables -F", C.GREEN)}                  Flush (delete) all rules

{colored("Policy:", C.BOLD)} The default action when no rule matches.
  {colored("iptables -P INPUT DROP", C.GREEN)}       Default policy: drop all input
""",
        "simulated_output": textwrap.dedent("""\
            $ sudo iptables -L -n -v
            Chain INPUT (policy DROP 0 packets, 0 bytes)
             pkts bytes target     prot opt in     out     source               destination
             1234  98K ACCEPT     all  --  lo     *       0.0.0.0/0            0.0.0.0/0
             5678 450K ACCEPT     all  --  *      *       0.0.0.0/0            0.0.0.0/0            state RELATED,ESTABLISHED
              234  14K ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:22
              567  34K ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:80
              890  53K ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:443
               23  1380 LOG       all  --  *      *       0.0.0.0/0            0.0.0.0/0            LOG flags 0 level 4 prefix "INPUT-DROP: "

            Chain FORWARD (policy DROP 0 packets, 0 bytes)
             pkts bytes target     prot opt in     out     source               destination

            Chain OUTPUT (policy ACCEPT 8901 packets, 670K bytes)
             pkts bytes target     prot opt in     out     source               destination"""),
        "task": "Looking at the iptables output, what is the default policy for the INPUT chain?",
        "hint": "Look at 'Chain INPUT (policy ...)' at the top of the output.",
        "check": lambda answer: "drop" in answer.strip().lower(),
        "answer": "DROP",
    },
    {
        "module": "Firewall & Security",
        "title": "nmap Scan Types",
        "explanation": f"""
{colored("nmap", C.YELLOW, C.BOLD)} is the premier network scanner for security auditing
and network discovery.

{colored("Common scan types:", C.BOLD)}
  {colored("nmap HOST", C.GREEN)}                     Default TCP SYN scan (most common)
  {colored("nmap -sT HOST", C.GREEN)}                 TCP connect scan (full handshake)
  {colored("nmap -sS HOST", C.GREEN)}                 TCP SYN scan (stealthy, default w/root)
  {colored("nmap -sU HOST", C.GREEN)}                 UDP scan (slow but important)
  {colored("nmap -sV HOST", C.GREEN)}                 Version detection (probe open ports)
  {colored("nmap -O HOST", C.GREEN)}                  OS detection
  {colored("nmap -A HOST", C.GREEN)}                  Aggressive (OS + version + scripts + trace)

{colored("Port selection:", C.BOLD)}
  {colored("-p 22", C.GREEN)}            Scan specific port
  {colored("-p 22,80,443", C.GREEN)}     Scan multiple ports
  {colored("-p 1-1000", C.GREEN)}        Scan port range
  {colored("-p-", C.GREEN)}              Scan ALL 65535 ports
  {colored("--top-ports 100", C.GREEN)}  Most common 100 ports

{colored("Host discovery:", C.BOLD)}
  {colored("-sn", C.GREEN)}              Ping scan (no port scan)
  {colored("-Pn", C.GREEN)}              Skip ping, assume host is up
""",
        "simulated_output": textwrap.dedent("""\
            $ nmap -sV 192.168.1.10
            Starting Nmap 7.94 ( https://nmap.org ) at 2024-01-15 10:30 UTC
            Nmap scan report for server.local (192.168.1.10)
            Host is up (0.0023s latency).
            Not shown: 994 closed tcp ports (reset)
            PORT     STATE    SERVICE     VERSION
            22/tcp   open     ssh         OpenSSH 8.9p1 Ubuntu 3ubuntu0.4
            25/tcp   filtered smtp
            80/tcp   open     http        nginx 1.24.0
            443/tcp  open     ssl/http    nginx 1.24.0
            3306/tcp open     mysql       MySQL 8.0.35
            8080/tcp open     http-proxy  Apache Tomcat 9.0.83

            Service detection performed. Please report any incorrect results at https://nmap.org/submit/.
            Nmap done: 1 IP address (1 host up) scanned in 12.34 seconds"""),
        "task": "In the nmap output, what does 'filtered' mean for port 25/smtp? (choose: open, closed, or blocked-by-firewall)",
        "hint": "Filtered means nmap could not determine if the port is open because something (a firewall) is blocking the probes.",
        "check": lambda answer: "firewall" in answer.strip().lower() or "blocked" in answer.strip().lower(),
        "answer": "blocked-by-firewall",
    },
    {
        "module": "Firewall & Security",
        "title": "Reading nmap Output",
        "explanation": f"""
Understanding {colored("nmap", C.YELLOW, C.BOLD)} results is crucial for security work.

{colored("Port states:", C.BOLD)}
  {colored("open", C.GREEN)}        Service is accepting connections
  {colored("closed", C.RED)}      Port is accessible but no service listening
  {colored("filtered", C.YELLOW)}    Firewall is blocking the probe
  {colored("unfiltered", C.CYAN)}  Port is accessible, but can't tell if open/closed
  {colored("open|filtered", C.YELLOW)}  Can't determine if open or filtered

{colored("With -sV (version detection):", C.BOLD)}
  nmap probes open ports to determine the service and version.
  This is extremely useful for finding outdated software.

{colored("With -sC or --script:", C.BOLD)}
  nmap runs NSE (Nmap Scripting Engine) scripts for deeper analysis:
  - Default scripts: basic service info
  - Vuln scripts: {colored("nmap --script vuln HOST", C.GREEN)}
  - Specific: {colored("nmap --script http-title HOST", C.GREEN)}

{colored("Output formats:", C.BOLD)}
  {colored("-oN file.txt", C.GREEN)}    Normal output to file
  {colored("-oX file.xml", C.GREEN)}    XML output (for tools)
  {colored("-oG file.gnmap", C.GREEN)}  Grepable output
  {colored("-oA basename", C.GREEN)}    All three formats at once
""",
        "simulated_output": textwrap.dedent("""\
            $ nmap -A 10.0.0.50
            Starting Nmap 7.94 ( https://nmap.org ) at 2024-01-15 10:45 UTC
            Nmap scan report for webserver.internal (10.0.0.50)
            Host is up (0.0010s latency).
            Not shown: 997 closed tcp ports (reset)
            PORT    STATE SERVICE  VERSION
            22/tcp  open  ssh      OpenSSH 7.6p1 Ubuntu 4ubuntu0.7
            80/tcp  open  http     Apache httpd 2.4.29 ((Ubuntu))
            |_http-title: Welcome to Our Site
            |_http-server-header: Apache/2.4.29 (Ubuntu)
            443/tcp open  ssl/http Apache httpd 2.4.29 ((Ubuntu))
            |_ssl-date: TLS randomness does not represent time
            | ssl-cert: Subject: commonName=webserver.internal
            | Not valid after:  2024-02-15T10:00:00
            |_http-title: Welcome to Our Site
            OS details: Linux 4.15 - 5.8
            Network Distance: 1 hop

            TRACEROUTE
            HOP RTT     ADDRESS
            1   1.00 ms webserver.internal (10.0.0.50)

            Nmap done: 1 IP address (1 host up) scanned in 25.67 seconds"""),
        "task": "From the nmap -A output above, how many OPEN ports were found on the target? (just the number)",
        "hint": "Count each line showing STATE as 'open' in the PORT table.",
        "check": lambda answer: answer.strip() == "3",
        "answer": "3",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # Module: Bonus / Mixed Challenges
    # ══════════════════════════════════════════════════════════════════════════
    {
        "module": "Ping & Traceroute",
        "title": "Ping Basics",
        "explanation": f"""
{colored("ping", C.YELLOW, C.BOLD)} sends ICMP Echo Request packets to test reachability
and measure round-trip time.

{colored("Syntax:", C.BOLD)}
  {colored("ping HOST", C.GREEN)}              Continuous ping (Ctrl+C to stop)
  {colored("ping -c 4 HOST", C.GREEN)}         Send exactly 4 pings
  {colored("ping -i 0.5 HOST", C.GREEN)}       Ping every 0.5 seconds
  {colored("ping -W 2 HOST", C.GREEN)}         Wait 2 seconds for response
  {colored("ping -s 1000 HOST", C.GREEN)}      Send 1000-byte packets

{colored("Understanding the output:", C.BOLD)}
  {colored("64 bytes from ...", C.CYAN)}        Successful response
  {colored("icmp_seq=N", C.CYAN)}               Sequence number (detect packet loss)
  {colored("ttl=N", C.CYAN)}                    Time To Live (hops remaining)
  {colored("time=N ms", C.CYAN)}                Round-trip time

{colored("Summary statistics:", C.BOLD)}
  - Packets transmitted / received / lost
  - min / avg / max / stddev round-trip times
""",
        "simulated_output": textwrap.dedent("""\
            $ ping -c 4 8.8.8.8
            PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
            64 bytes from 8.8.8.8: icmp_seq=1 ttl=118 time=12.3 ms
            64 bytes from 8.8.8.8: icmp_seq=2 ttl=118 time=11.8 ms
            64 bytes from 8.8.8.8: icmp_seq=3 ttl=118 time=14.1 ms
            64 bytes from 8.8.8.8: icmp_seq=4 ttl=118 time=12.0 ms

            --- 8.8.8.8 ping statistics ---
            4 packets transmitted, 4 received, 0% packet loss, time 3004ms
            rtt min/avg/max/mdev = 11.800/12.550/14.100/0.880 ms"""),
        "task": "What is the average round-trip time shown in the ping statistics? (just the number with decimal, e.g. 12.550)",
        "hint": "Look at the 'rtt min/avg/max/mdev' line — the avg is the second number.",
        "check": lambda answer: "12.55" in answer.strip(),
        "answer": "12.550",
    },
    {
        "module": "Ping & Traceroute",
        "title": "Traceroute — Tracing the Path",
        "explanation": f"""
{colored("traceroute", C.YELLOW, C.BOLD)} shows each router (hop) between you and the destination.
It works by sending packets with increasing TTL values.

{colored("Syntax:", C.BOLD)}
  {colored("traceroute HOST", C.GREEN)}            Standard traceroute (UDP)
  {colored("traceroute -I HOST", C.GREEN)}         Use ICMP instead of UDP
  {colored("traceroute -T HOST", C.GREEN)}         Use TCP SYN instead
  {colored("traceroute -n HOST", C.GREEN)}         Numeric only (no DNS resolution)
  {colored("traceroute -m 20 HOST", C.GREEN)}      Max 20 hops

{colored("Reading the output:", C.BOLD)}
  Each line = one hop (router) on the path
  Three time measurements per hop (three probes sent)
  {colored("* * *", C.RED)} means the router didn't respond (firewall or configured to not reply)

{colored("Alternative tools:", C.BOLD)}
  {colored("mtr HOST", C.GREEN)}         Combined ping + traceroute (live updating)
  {colored("tracepath HOST", C.GREEN)}    Similar to traceroute, no root needed
""",
        "simulated_output": textwrap.dedent("""\
            $ traceroute -n 8.8.8.8
            traceroute to 8.8.8.8 (8.8.8.8), 30 hops max, 60 byte packets
             1  192.168.1.1  1.234 ms  1.102 ms  0.987 ms
             2  10.10.0.1  5.432 ms  5.321 ms  5.210 ms
             3  172.16.50.1  8.765 ms  8.654 ms  8.543 ms
             4  * * *
             5  209.85.248.45  12.345 ms  12.234 ms  12.123 ms
             6  108.170.232.10  13.456 ms  13.345 ms  13.234 ms
             7  8.8.8.8  12.567 ms  12.456 ms  12.345 ms"""),
        "task": "How many hops did it take to reach 8.8.8.8? (just the number)",
        "hint": "Count the hop numbers — the last one that reaches the destination is the total hops.",
        "check": lambda answer: answer.strip() == "7",
        "answer": "7",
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
        self.sandbox_dir = tempfile.mkdtemp(prefix="net_tutor_")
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

def print_simulated_output(output_text):
    """Display simulated command output in a styled box."""
    print(colored("\n  Simulated Output:", C.CYAN, C.BOLD))
    hr("·")
    for line in output_text.rstrip().split("\n"):
        print(f"    {colored(line, C.WHITE)}")
    hr("·")


# ─── Cheatsheet ──────────────────────────────────────────────────────────────

def show_cheatsheet():
    print(f"""
{colored("  LINUX NETWORKING TOOLS CHEATSHEET", C.YELLOW, C.BOLD)}
{colored("  ══════════════════════════════════", C.YELLOW)}

  {colored("--- ip / ifconfig ---", C.CYAN, C.BOLD)}
    ip addr show          Show all interfaces and IPs
    ip a                  Shorthand for ip addr show
    ip route show         Show routing table
    ip r                  Shorthand for ip route show
    ip link show          Show link-layer info
    ip link set eth0 up   Bring interface up
    ip addr add IP dev X  Add IP to interface
    ifconfig              Legacy: show interfaces
    ifconfig eth0         Legacy: show specific interface

  {colored("--- ss / netstat ---", C.CYAN, C.BOLD)}
    ss -tlnp              TCP listening, numeric, with process
    ss -tunlp             TCP+UDP listening, numeric, process
    ss -tan               All TCP connections, numeric
    ss state established  Filter by state
    ss sport = :80        Filter by source port
    ss dst 10.0.0.1       Filter by destination
    netstat -tlnp         Legacy: TCP listening + process

  {colored("--- dig / nslookup / host ---", C.CYAN, C.BOLD)}
    dig example.com       A record lookup
    dig example.com MX    Mail server records
    dig example.com NS    Name server records
    dig example.com ANY   All records
    dig @8.8.8.8 HOST     Query specific DNS server
    dig -x IP             Reverse DNS lookup
    dig +short HOST       Short output (just the answer)
    nslookup HOST         Simple lookup
    host HOST             Simplest lookup

  {colored("--- curl ---", C.CYAN, C.BOLD)}
    curl URL              GET request
    curl -s URL           Silent (no progress)
    curl -v URL           Verbose (show headers)
    curl -I URL           HEAD request (headers only)
    curl -L URL           Follow redirects
    curl -o FILE URL      Save to file
    curl -X POST -d DATA URL   POST with data
    curl -H 'Header: val' URL  Custom header
    curl -d @file.json URL     POST data from file
    curl -o /dev/null -s -w "%{{http_code}}" URL  Just status code

  {colored("--- nc (netcat) ---", C.CYAN, C.BOLD)}
    nc -zv HOST PORT      Test if port is open
    nc -zv HOST 20-80     Scan port range
    nc -v HOST PORT       Connect + banner grab
    nc -l -p PORT         Listen on port
    nc -l -p PORT > file  Receive file
    nc HOST PORT < file   Send file
    echo 'x' | nc -w3 HOST PORT  Send with timeout

  {colored("--- ping ---", C.CYAN, C.BOLD)}
    ping HOST             Continuous ping
    ping -c 4 HOST        Send 4 pings
    ping -i 0.5 HOST      Interval 0.5s
    ping -W 2 HOST        Timeout 2s

  {colored("--- traceroute ---", C.CYAN, C.BOLD)}
    traceroute HOST       Trace route (UDP)
    traceroute -I HOST    Trace route (ICMP)
    traceroute -n HOST    Numeric only
    mtr HOST              Live trace + ping

  {colored("--- tcpdump ---", C.CYAN, C.BOLD)}
    tcpdump -i eth0       Capture on interface
    tcpdump -nn           Numeric (no resolution)
    tcpdump -c 10         Capture 10 packets
    tcpdump -w file.pcap  Write to file
    tcpdump -r file.pcap  Read from file
    tcpdump port 80       Filter by port
    tcpdump host 10.0.0.1 Filter by host
    tcpdump tcp           TCP only
    tcpdump -A            ASCII payload
    tcpdump -X            Hex + ASCII payload

  {colored("--- iptables ---", C.CYAN, C.BOLD)}
    iptables -L -n -v     List all rules (verbose, numeric)
    iptables -A INPUT -p tcp --dport 80 -j ACCEPT   Allow port 80
    iptables -A INPUT -s IP -j DROP                  Block source IP
    iptables -P INPUT DROP                           Default policy
    iptables -F           Flush all rules
    iptables -D INPUT N   Delete rule N

  {colored("--- nmap ---", C.CYAN, C.BOLD)}
    nmap HOST             Default scan
    nmap -sV HOST         Version detection
    nmap -sS HOST         SYN scan (stealthy)
    nmap -sU HOST         UDP scan
    nmap -O HOST          OS detection
    nmap -A HOST          Aggressive (all detection)
    nmap -p 22,80 HOST    Specific ports
    nmap -p- HOST         All 65535 ports
    nmap -sn SUBNET       Ping sweep (host discovery)
    nmap --script vuln H  Run vulnerability scripts
    nmap -oN out.txt HOST Save to file
""")


# ─── Main UI Screens ─────────────────────────────────────────────────────────

MODULE_COLORS = {
    "Network Interfaces": C.GREEN,
    "Connections & Ports": C.BLUE,
    "DNS Lookups": C.YELLOW,
    "HTTP & curl": C.MAGENTA,
    "Netcat (nc)": C.CYAN,
    "Packet Analysis": C.RED,
    "Firewall & Security": C.RED,
    "Ping & Traceroute": C.GREEN,
}


def show_lesson(state):
    lesson = LESSONS[state.current_lesson]
    idx = state.current_lesson
    total = len(LESSONS)

    clear_screen()

    # Header
    module_color = MODULE_COLORS.get(lesson["module"], C.WHITE)

    mod_name = lesson['module']
    print(f"\n  {colored(f'[{mod_name}]', module_color, C.BOLD)}  Lesson {idx + 1}/{total}")
    print(f"  {colored(lesson['title'], C.WHITE, C.BOLD)}")
    print(f"  {progress_bar(len(state.lessons_passed), total)}")
    hr()

    # Explanation
    print(lesson["explanation"])
    hr()

    # Simulated output
    if lesson.get("simulated_output"):
        print_simulated_output(lesson["simulated_output"])

    # Task
    print(f"\n  {colored('TASK:', C.YELLOW, C.BOLD)} {lesson['task']}")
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
    print(f"    {colored('s', C.YELLOW, C.BOLD)}tart   — Start/continue lessons from where you left off")
    print(f"    {colored('j', C.YELLOW, C.BOLD)}ump N  — Jump to lesson N")
    print(f"    {colored('c', C.YELLOW, C.BOLD)}heat   — Show networking tools cheatsheet")
    print(f"    {colored('q', C.YELLOW, C.BOLD)}uit    — Exit")
    print()


def show_completion(state):
    clear_screen()
    total = len(LESSONS)
    score = state.score

    print(colored("""
   ╔══════════════════════════════════════════════════════╗
   ║                                                      ║
   ║            CONGRATULATIONS!                          ║
   ║                                                      ║
   ║   You've completed all networking lessons!           ║
   ║                                                      ║
   ╚══════════════════════════════════════════════════════╝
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
        "Try 'mtr' for a live-updating combined ping + traceroute display!",
        "Use 'ss -s' for a quick summary of all socket statistics.",
        "curl supports --retry N to automatically retry failed requests.",
        "Use 'dig +trace' to follow the full DNS resolution chain from root servers.",
        "tcpdump can write to pcap files that Wireshark can open for GUI analysis.",
        "nmap -sn 192.168.1.0/24 quickly discovers all hosts on your local network.",
        "iptables-save and iptables-restore let you backup/restore firewall rules.",
    ]
    import random
    print(colored(f"  Pro tip: {random.choice(tips)}", C.CYAN))
    print()


# ─── Answer Processing ───────────────────────────────────────────────────────

def process_answer(user_input, lesson):
    """Process user input as an answer to the current lesson's question.

    For this quiz-based tutor:
    - If the input starts with a networking tool name, show the simulated output
      and treat it as a command answer
    - Otherwise, treat it as a text/number answer

    Returns (is_correct, feedback_msg)
    """
    stripped = user_input.strip()

    # Check the answer via the lesson's check lambda
    try:
        is_correct = lesson["check"](stripped)
    except Exception:
        is_correct = False

    if is_correct:
        return True, None
    else:
        return False, None


# ─── Lesson Runner ────────────────────────────────────────────────────────────

def run_lesson(state):
    lesson = LESSONS[state.current_lesson]

    show_lesson(state)

    attempts = 0
    while True:
        print(f"  Type {colored('hint', C.YELLOW)} for a hint, {colored('show', C.YELLOW)} to see the answer, {colored('skip', C.YELLOW)} to skip, or {colored('menu', C.YELLOW)} to go back.\n")

        try:
            user_input = input(colored("  > ", C.GREEN, C.BOLD)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return "menu"

        if not user_input:
            continue

        if user_input.lower() == "menu":
            return "menu"

        if user_input.lower() == "skip":
            print(colored("\n  Skipping...", C.YELLOW))
            state.current_lesson = min(state.current_lesson + 1, len(LESSONS) - 1)
            return "next"

        if user_input.lower() == "hint":
            state.hints_used += 1
            print(f"\n  {colored('HINT:', C.YELLOW, C.BOLD)} {colored(lesson['hint'], C.YELLOW)}\n")
            continue

        if user_input.lower() == "show":
            state.hints_used += 1
            print(f"\n  {colored('ANSWER:', C.YELLOW, C.BOLD)} {colored(lesson['answer'], C.GREEN)}\n")
            continue

        if user_input.lower() == "output":
            if lesson.get("simulated_output"):
                print_simulated_output(lesson["simulated_output"])
            else:
                print(colored("  No simulated output for this lesson.", C.DIM))
            continue

        # Process the answer
        state.total_attempts += 1
        attempts += 1

        is_correct, feedback = process_answer(user_input, lesson)

        if is_correct:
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
            if user_input.strip() != lesson["answer"]:
                print(colored(f"\n  Reference answer: {lesson['answer']}", C.DIM))

            print()
            input(colored("  Press Enter to continue...", C.DIM))

            state.current_lesson += 1
            return "next"
        else:
            print(colored("\n  Not quite right. Check your answer and try again.", C.YELLOW))
            print(colored("  Type 'hint' if stuck, 'output' to see the simulated output again.\n", C.DIM))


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

            elif choice in ("c", "cheat", "cheatsheet"):
                clear_screen()
                show_cheatsheet()
                input(colored("  Press Enter to return to menu...", C.DIM))

            else:
                print(colored("  Unknown command. Try: s, j N, c, or q", C.RED))
                input(colored("  Press Enter...", C.DIM))

    finally:
        state.cleanup()
        print(colored("\n  Thanks for learning Linux networking! Stay connected.\n", C.CYAN))


if __name__ == "__main__":
    main()
