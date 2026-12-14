# Kleberson Duarte Santos

**Software developer · back-end, infrastructure and security** · São Bernardo do Campo, Brazil

Systems Development technician (ETEC Lauro Gomes and E.E. Maria Nilde Marcellani). I like building the parts that have to be right:
APIs that do not double-spend or double-book, authentication that does not leak accounts, and servers that are hardened by code instead of by hand.
I am looking for an **internship, apprenticeship or junior role** in back-end, full-stack, infrastructure or security.

[LinkedIn](https://www.linkedin.com/in/klebersonduarte) · [Email](mailto:klebersonduartesantos39@gmail.com) · [Instagram](https://instagram.com/k3lller)

## What I work with

- **Back-end:** Java (Spring Boot), Python (FastAPI), Node.js (Express), PHP · PostgreSQL, MySQL
- **Front-end and mobile:** React, Next.js, TypeScript · Android (Java), React Native
- **Infrastructure:** Docker, GitHub Actions, Linux, Ansible, Nginx
- **Security and networking:** TCP/IP, TLS, packet analysis (scapy, Wireshark), Linux hardening
- **Learning now:** Microsoft Azure (AZ-900), Google Cloud, Kubernetes and machine learning

## Selected work

**Back-end**
- **financial-api** — simulated wallet in Java 21 / Spring Boot: every operation in one transaction, row locking against concurrent withdrawals, weighted average price. 33 tests.
- **appointments-api** — FastAPI scheduling service where double booking is blocked twice, in the service and by a partial unique index; a test fires 10 concurrent requests and exactly one wins. 41 tests.
- **[AuthenticationSystem](https://github.com/KlebersonDuarte/AuthenticationSystem)** — React + Node.js auth with email verification, single-use reset tokens stored as hashes, rate limiting and no account enumeration. 39 integration tests against MySQL.

**Security and infrastructure**
- **linux-hardening-lab** — Ansible roles for SSH, firewall, fail2ban, auditd and kernel settings, with an idempotence test in CI.
- **secscan** · **net-scanner** · **pcap-analyzer** — async port and TLS auditing, subnet discovery with a scope guard, and detection of port scans, ARP spoofing and cleartext credentials in captures.

**Learning by building from scratch**
- An interpreter for a small language with Portuguese keywords, a 2D engine in C++ that embeds Python, and neural networks, an RNN and Q-learning written without ML libraries.

Most of these repositories are private while I finish their documentation. I am happy to walk through the code in an interview.

## How I work

The back-end and security projects ship with a README that explains how to run and test them, automated tests (pytest, JUnit, node:test) and CI on GitHub Actions.
I keep a short, honest list of known limitations in each project instead of pretending it is finished.
