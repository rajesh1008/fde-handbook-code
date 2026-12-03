# The Forward Deployed Engineer Handbook — Companion Code

**Author:** Rajesh Ranjan Mahapatra

Complete chapterwise code, executable labs, figures, and the `fieldkit` engineering library for *The Forward Deployed Engineer Handbook*.

## Quick Start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e 04-code/fieldkit pytest numpy matplotlib scipy jsonschema
pytest -q 04-code/fieldkit/tests
```

## Chapterwise Code Directory

| Chapter | Part | Title & Code Link | Contents |
|---|---|---|---|
| 1 | Part I | [What Forward Deployed Engineering Is, Where It Lives and When a Customer Needs It](chapters/ch01/) | 15 files |
| 2 | Part I | [The Economics of Deployment: Demos, the Integration Tax and Margin](chapters/ch02/) | 23 files |
| 3 | Part I | [The First Week Done Wrong, and the Baseline Engagement](chapters/ch03/) | 11 files |
| 4 | Part II | [Discovery: Finding the Real Workflow and Asking the Right Questions](chapters/ch04/) | 29 files |
| 5 | Part II | [Stakeholders, Decision Authority and Organizational Adoption](chapters/ch05/) | 16 files |
| 6 | Part II | [Scope, Success Criteria, Claim Status and the Technical Bid](chapters/ch06/) | 27 files |
| 7 | Part II | [Deterministic First: Classifying Work and Estimating the Integration Tax](chapters/ch07/) | 26 files |
| 8 | Part II | [Running the Engagement, and the Greystone Scoping Workshop](chapters/ch08/) | 29 files |
| 9 | Part III | [Access, Synthetic, Sampled and Shadowed Data](chapters/ch09/) | 30 files |
| 10 | Part III | [Identity, Networks, Model Gateways and Multi-Cloud Estates](chapters/ch10/) | 39 files |
| 11 | Part III | [Legacy Systems, Event-Driven Integration, Data Readiness and Lineage](chapters/ch11/) | 40 files |
| 12 | Part IV | [Retrieval, Knowledge Graphs and Context Engineering](chapters/ch12/) | 12 files |
| 13 | Part IV | [Surface, Brain and Protocols: MCP, A2A and Enterprise Interoperability](chapters/ch13/) | 12 files |
| 14 | Part IV | [Agents That Act: Durable Execution, Orchestration and Governed Tools](chapters/ch14/) | 15 files |
| 15 | Part IV | [Evaluation With the Customer's Experts: Calibration, Routing and Subgroup Analysis](chapters/ch15/) | 25 files |
| 16 | Part IV | [Guardrails, Quality Engineering and CI/CD for Models and Agents](chapters/ch16/) | 31 files |
| 17 | Part IV | [Small Models, Private Inference and Inference Economics](chapters/ch17/) | 14 files |
| 18 | Part IV | [Human-Centered Review: Oversight, Workload, Accessibility and Trust](chapters/ch18/) | 1 files |
| 19 | Part IV | [Workshop: The Caldwell Claims-Intake Agent](chapters/ch19/) | 14 files |
| 20 | Part V | [Security Review, Threat Modeling, Red-Teaming and AI Supply-Chain Security](chapters/ch20/) | 26 files |
| 21 | Part V | [Model Risk, Data Protection, Fairness and the Assurance Crosswalk](chapters/ch21/) | 25 files |
| 22 | Part V | [Procurement, Contracts and the Five Gates](chapters/ch22/) | 24 files |
| 23 | Part V | [Workshop: Passing Greystone's Security Review](chapters/ch23/) | 13 files |
| 24 | Part VI | [Shadow Mode, the Pilot and the Evidence Pack](chapters/ch24/) | 21 files |
| 25 | Part VI | [Production Observability, SRE and the First Ninety Days](chapters/ch25/) | 11 files |
| 26 | Part VI | [Hand-Over, Managed Service and Proving Realized Value](chapters/ch26/) | 21 files |
| 27 | Part VII | [Staffing, Hiring, the FDE Interview and the Career to Principal](chapters/ch27/) | 28 files |
| 28 | Part VII | [Pricing, Platform and Scaling the Practice](chapters/ch28/) | 36 files |
| 29 | Part VIII | [Four Deployments End to End: Patterns and Anti-Patterns](chapters/ch29/) | 28 files |
| 30 | Part VIII | [The Enterprise FDE Capstone](chapters/ch30/) | 1 files |
| Epilogue | Back Matter | [Where This Is Going](chapters/epilogue/) | 9 files |

## Repository Layout

- `chapters/ch01/` .. `chapters/ch30/` + `chapters/epilogue/` — Browsable chapterwise code folders matching the 30-chapter handbook.
- `04-code/fieldkit/` — Core Python library (`696 passed, 1 skipped` on Python 3.12.13) covering discovery stats, adoption, acceptance pass rules, durable agents, MCP/A2A interop, human-centered review, AI supply-chain security, governance crosswalks, procurement state machines, OTel GenAI SRE, causal DiD value measurement, vendor exit, practice staffing, scaling, and the end-to-end capstone.
- `04-code/ch01/` .. `04-code/ch52/` — Preserved original lab runner directories for backward compatibility with all listing paths.
- `03-figures/` — Reproducible matplotlib scripts generating the handbook figures.
