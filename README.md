<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-banner.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-banner-light.svg" />
  <img
    alt="Sajid Ali Ansari (sajid-sec) — Cybersecurity Student, Detection Engineering and Python Tooling"
    src="./assets/sakura-banner.svg"
    width="100%"
  />
</picture>

<br/><br/>

Cybersecurity student building practical Python utilities for log anomaly detection and software supply-chain auditing, while developing strong foundations in detection engineering, networking, and Linux systems.

<br/>

<a href="https://tryhackme.com/p/Tzaphkiel">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-badge-thm.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-badge-thm-light.svg" />
    <img alt="Top 2% on TryHackMe profile" src="./assets/sakura-badge-thm.svg" width="205" />
  </picture>
</a>
&nbsp;
<a href="https://coursera.org/share/e3b2de36af10d1595fd6193c1cb717db">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-badge-cert.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-badge-cert-light.svg" />
    <img alt="Google Professional Cybersecurity Certificate verification" src="./assets/sakura-badge-cert.svg" width="205" />
  </picture>
</a>
&nbsp;
<a href="https://www.linkedin.com/in/sajid-ali-ansari-466644288">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-badge-hire.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-badge-hire-light.svg" />
    <img alt="Open to SOC Analyst and detection engineering roles (LinkedIn)" src="./assets/sakura-badge-hire.svg" width="205" />
  </picture>
</a>

</div>

<br/>

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-divider.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-divider-light.svg" />
  <img alt="Section divider" src="./assets/sakura-divider.svg" width="100%" />
</picture>
</div>

## About me

I'm a **BTech–MTech Integrated CSE (Cybersecurity)** student (`2025–2030`) at **UPSIFS Lucknow** (affiliated with **NFSU Gandhinagar**). I focus on building small, testable Python security utilities and exploring blue-team detection engineering, log triage, and dependency auditing while strengthening my fundamentals in networking, Linux systems, and systems programming. I'm aiming for **SOC Analyst** and **Junior Detection Engineering** roles.

### Technical interests

| Focus Area | Core Scope |
|---|---|
| **Security Operations & Detection Engineering** | Windowed statistical log analysis, alert threshold tuning, and telemetry inspection |
| **Threat & Log Analysis** | Parsing SSH and Apache/Nginx logs to identify brute-force spikes and post-attack anomalies |
| **Application & Dependency Security** | Auditing Python requirements against `OSV.dev` CVEs, PyPI metadata, and typosquatting checks |
| **Network Security** | Packet capture analysis and service inspection using `Wireshark`, `tcpdump`, and `Nmap` |
| **Python & Systems Programming** | Writing security tooling in `Python`, backed by foundational `C`, `C++`, `Bash`, and `SQL` |
| **Linux & Operating Systems** | Daily workflows across `Ubuntu`, `Kali Linux`, shell scripting, and `Git` version control |

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-divider.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-divider-light.svg" />
  <img alt="Section divider" src="./assets/sakura-divider.svg" width="100%" />
</picture>
</div>

## Featured projects

<div align="center">
  <a href="https://github.com/sajid-sec/Skewsentry">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-card-skewsentry.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-card-skewsentry-light.svg" />
      <img alt="Detection: Skewsentry — Computes Pearson's skewness on sliding log windows to catch brute-force spikes and slow exfiltration (68 tests)" src="./assets/sakura-card-skewsentry.svg" width="416" />
    </picture>
  </a>
  <a href="https://github.com/sajid-sec/ChainSentry">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-card-chainsentry.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-card-chainsentry-light.svg" />
      <img alt="Supply chain: ChainSentry — Checks requirements.txt for OSV.dev CVEs, Levenshtein typosquatting, and PyPI staleness" src="./assets/sakura-card-chainsentry.svg" width="416" />
    </picture>
  </a>
  <a href="https://github.com/sajid-sec/log-analyzer">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-card-log-analyzer.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-card-log-analyzer-light.svg" />
      <img alt="Log analysis: log-analyzer — Flags 4+ failed HTTP logins in 5m, spots post-attack 200/302 compromises, and exports JSON threat reports" src="./assets/sakura-card-log-analyzer.svg" width="416" />
    </picture>
  </a>
  <a href="https://github.com/sajid-sec/brute-force-simulator">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-card-brute-force.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-card-brute-force-light.svg" />
      <img alt="Lab: brute-force-simulator — Local-only educational Flask login page and Python requests script to study attacks and generate test logs" src="./assets/sakura-card-brute-force.svg" width="416" />
    </picture>
  </a>
</div>

<br/>

| Project | Overview & Verified Stack |
|---|---|
| [**SkewSentry**](https://github.com/sajid-sec/Skewsentry)<br/>`Detection` | Computes Pearson's median skewness on sliding SSH & Apache/Nginx log windows to flag brute-force spikes and slow exfiltration without ML or signatures (`68` automated tests).<br/>`Python` · `SciPy` · `Rich` · `pytest` |
| [**ChainSentry**](https://github.com/sajid-sec/ChainSentry)<br/>`Supply chain` | Audits `requirements.txt` dependencies against `OSV.dev` CVEs, Levenshtein typosquatting distance, and PyPI release staleness, scoring packages `HIGH`, `MEDIUM`, or `LOW`.<br/>`Python` · `OSV.dev` · `Levenshtein` · `Rich` |
| [**log-analyzer**](https://github.com/sajid-sec/log-analyzer)<br/>`Log monitoring` | Scans Apache/Nginx access logs for `4+` failed logins in `5` minutes, flags IPs that later receive `HTTP 200/302`, and exports JSON threat reports.<br/>`Python` · `Regex` · `JSON` |
| [**brute-force-simulator**](https://github.com/sajid-sec/brute-force-simulator)<br/>`Security lab` | Controlled local-only educational lab pairing a Flask login page with a `Requests` script to study credential attacks and generate test logs.<br/>`Python` · `Flask` · `Requests` |

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-divider.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-divider-light.svg" />
  <img alt="Section divider" src="./assets/sakura-divider.svg" width="100%" />
</picture>
</div>

## Skills and tools

| Category | Technologies & Tools |
|---|---|
| **Detection & SIEM** | `Splunk` · `Google Chronicle` · `Wazuh (Exploratory)` · `Wireshark` · `tcpdump` |
| **Analysis & Assessment** | `Nmap` · `Burp Suite` · `Metasploit` · `John the Ripper` · `Hashcat` · `CyberChef` · `ExifTool` · `fcrackzip` |
| **Languages & Libraries** | `Python` (`scipy`, `matplotlib`, `rich`, `pytest`, `Requests`, `python-Levenshtein`, `Flask`, `Regex`, `JSON`) · `C` · `C++` · `Bash` · `SQL` |
| **Frameworks & Systems** | `NIST CSF` · `OWASP Top 10` · `Defense in Depth` · `Linux (Ubuntu, Kali)` · `Git` · `GitHub` |

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-divider.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-divider-light.svg" />
  <img alt="Section divider" src="./assets/sakura-divider.svg" width="100%" />
</picture>
</div>

## Learning and certifications

### Education
- **B.Tech–M.Tech Integrated CSE (Cybersecurity)** (`2025–2030`) — UPSIFS Lucknow (NFSU Gandhinagar)
- **Dean's Letter of Recommendation** — UPSIFS Lucknow

### Certifications & Training
- [Google Professional Cybersecurity Certificate](https://coursera.org/share/e3b2de36af10d1595fd6193c1cb717db) (Feb 2026)
- TryHackMe Cyber Security 101
- Deloitte Cyber Job Simulation (Forage)

### Competitions & Practice
- **Smart India Hackathon:** College-level qualifier winner (`NER-SAFE 2026`, team of 6)
- **Digital Domination 2.0 (CIC Lucknow):** Placed `14th of 60` as Team Lead of *Byte Battalion*
- **Indian Army Terrier Cyber Quest 2026:** Participant
- **TryHackMe:** Top 2% ([Tzaphkiel](https://tryhackme.com/p/Tzaphkiel))

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-divider.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-divider-light.svg" />
  <img alt="Section divider" src="./assets/sakura-divider.svg" width="100%" />
</picture>
</div>

## Security tooling output & GitHub activity

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-chainsentry.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-chainsentry-light.svg" />
  <img
    alt="ChainSentry scan of ChainSentry/requirements.txt and Skewsentry/requirements.txt: 36 package entries scanned, 7 flagged (3 high, 4 medium), and 29 low risk"
    src="./assets/sakura-chainsentry.svg"
    width="100%"
  />
</picture>

<sub>Sample repository audit via <code>ChainSentry</code> (<code>ChainSentry/requirements.txt</code> + <code>Skewsentry/requirements.txt</code>): 36 package entries scanned — 7 flagged (3 HIGH, 4 MEDIUM), 29 LOW.</sub>

<br/><br/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-skewsentry.png" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-skewsentry-light.png" />
  <img
    alt="SkewSentry chart generated from a bundled 120-minute sample Apache access log"
    src="./assets/sakura-skewsentry.png"
    width="100%"
  />
</picture>

<sub>Chart generated from a bundled 120-minute sample Apache log (not live traffic).</sub>

</div>

### Contribution snake

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-snake-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-snake-light.svg" />
  <img alt="GitHub contribution snake for sajid-sec" src="./assets/sakura-snake-dark.svg" width="100%" />
</picture>

</div>

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-divider.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-divider-light.svg" />
  <img alt="Section divider" src="./assets/sakura-divider.svg" width="100%" />
</picture>
</div>

## Contact

<div align="center">

<a href="https://www.linkedin.com/in/sajid-ali-ansari-466644288">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-btn-linkedin.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-btn-linkedin-light.svg" />
    <img alt="LinkedIn profile for Sajid Ali Ansari" src="./assets/sakura-btn-linkedin.svg" width="170" />
  </picture>
</a>
&nbsp;
<a href="mailto:sajidali20071901@gmail.com">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-btn-email.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-btn-email-light.svg" />
    <img alt="Email sajidali20071901@gmail.com" src="./assets/sakura-btn-email.svg" width="170" />
  </picture>
</a>

<br/><br/>

<a href="https://github.com/sajid-sec">GitHub</a> · <a href="https://www.linkedin.com/in/sajid-ali-ansari-466644288">LinkedIn</a> · <a href="https://tryhackme.com/p/Tzaphkiel">TryHackMe</a> · <a href="mailto:sajidali20071901@gmail.com">Email</a>

<br/><br/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/sakura-readme-footer.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/sakura-readme-footer-light.svg" />
  <img alt="sajid-sec · Sajid Ali Ansari · Kolkata, India" src="./assets/sakura-readme-footer.svg" width="100%" />
</picture>

</div>
