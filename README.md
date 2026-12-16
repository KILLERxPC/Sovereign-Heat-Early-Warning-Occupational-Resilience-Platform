# ThermoSentinel — International Heat & Air-Quality Early Warning Platform

> **A CPU-first, explainable, privacy-preserving multi-hazard early warning platform for public health agencies, municipal authorities, and occupational safety teams — detecting microclimate heat stress, sub-clinical renal strain, and compound environmental hazards days before peak hospital impact across international jurisdictions.**

[![Automated Tests](https://img.shields.io/badge/Automated%20Tests-284%20Passing%20(100%25)-success?style=flat-square)](tests/)
[![CPU First](https://img.shields.io/badge/Compute-CPU--First%20(No%20GPU%20Required)-black?style=flat-square)](requirements.txt)
[![International](https://img.shields.io/badge/Jurisdictions-5%20Regions%20(USD%20%7C%20EUR%20%7C%20INR%20%7C%20AED)-red?style=flat-square)](config/regions/)
[![Demo Mode](https://img.shields.io/badge/Demo%20Mode-6%20Guided%20Scenarios-111827?style=flat-square)](thermosentinel/demo/scenarios.py)
[![HL7 FHIR R4](https://img.shields.io/badge/Interoperability-HL7%20FHIR%20R4-orange?style=flat-square)](fhir_surveillance_bundle.json)
[![Privacy Shield](https://img.shields.io/badge/Privacy-Safe--Harbor%20%2B%20DP%20(k%E2%89%A550)-critical?style=flat-square)](thermosentinel/privacy/safe_harbor.py)
[![Hardware Edge](https://img.shields.io/badge/Sentinel%20IoT-ESP32%20Dual--Core-teal?style=flat-square)](hardware/sentinel_node/)

---

## 1. Overview & Key Capabilities

Outdoor heat extremes and concurrent particulate air pollution pose severe risks across industrial corridors, ports, logistics hubs, and construction zones worldwide. Traditional monitoring relies on coarse weather stations and retrospective hospital ED counts, missing localized asphalt heat-island buildup and early physiological deterioration.

**ThermoSentinel** unifies five capabilities on standard CPU hardware (with optional local LLM/GPU acceleration):

1. **Multi-Jurisdiction Operation (`config/regions/`):** Configured out of the box for `global_ilo` (ILO/ISO baseline), `us_southwest` (Phoenix / US OSHA), `eu_mediterranean` (Andalusia / EU-OSHA), `in_south` (Tamil Nadu / NDMA), and `ae_dubai` (Dubai / MOHRE) — dynamically switching coordinates, sites, currencies, emergency services, and statutory rules.
2. **Microclimate Sentinel Edge Mesh (`hardware/sentinel_node/`):** Pairs ambient air temperature/humidity (DHT22) with black-globe radiant temperature (DS18B20) on ESP32 nodes, eliminating open-air model cold bias (`+1.6°C` to `+3.8°C`) via server-side Stull/Bernard WBGT physics and physical `BOOT` button acknowledgements.
3. **Sub-Clinical & Compound Multi-Hazard Analytics:** Tracks 2021 CKD-EPI eGFR decline and KDIGO Stage 1–3 AKI trends (`+11.5d` early lead window), ISO 7933:2004 Predicted Heat Strain (`dTc/dt`, 72h nocturnal thermal debt), and non-linear Heat + PM10 synergy.
4. **Spatio-Temporal Causal Attribution & Municipal Staging:** Separates dormitory/clinic clusters from upstream industrial exposure sites using a Weibull incubation lag kernel and solves Mixed-Integer Linear Programming (MIP) cooling fleet staging + HL7 FHIR R4 `Bundle` exports.
5. **CPU-First Fenced AI & Privacy Safe-Harbor:** Runs deterministic grounded safety copilot, `FencedRAGValidator`, multilingual crew dispatches (`ar`, `en`, `ur`, `hi`, `ml`, `es`, `fr`, `ta`), differential privacy (`Laplace DP`), small-cell suppression (`k >= 50`), and HTTP `403` anti-disciplinary role shields with **zero GPU/CUDA requirement**.
6. **Interactive Demo Mode (`THERMOSENTINEL_DEMO_MODE=true`):** Ships with 6 curated demo scenarios, virtual Sentinel step escalation (`Normal -> Watch -> Warning -> Alert`), and live stream-dropout simulation so every view populates immediately offline.

---

## 2. Visual Showcase

The current interface is organized around four views: regional conditions, response actions, the sensor digital twin, and exposure analytics. All readings shown below are simulated demo data.

| Situation map | Alerts & dispatch |
| :---: | :---: |
| <img src="docs/images/situation-map-latest.png" alt="Latest ThermoSentinel situation map dashboard" width="480"> | <img src="docs/images/alerts-dispatch-latest.png" alt="Latest ThermoSentinel alerts and dispatch view" width="480"> |
| **See the heat picture.** Review the regional heat trend, risk map, priority sites, and a clearly labeled simulated-data banner. | **Coordinate a response.** Review heat alerts, worksite guidance, and response options in one place. |

| Sentinel hardware digital twin | Clinical & exposure analytics |
| :---: | :---: |
| <img src="docs/images/sentinel-hardware-latest.png" alt="Latest ThermoSentinel sentinel hardware digital twin view" width="480"> | <img src="docs/images/clinical-analytics-latest.png" alt="Latest ThermoSentinel clinical and exposure analytics view" width="480"> |
| **Compare site sensing with the model.** The demo view presents the ESP32 node, telemetry status, and on-site versus model WBGT values. | **Inspect exposure signals.** Explore heat-strain, multi-hazard, renal biomarker, and FHIR exchange panels. |
---

## Live demo and hosting

**Open the live demo:** [thermosentinel-demo.onrender.com](https://thermosentinel-demo.onrender.com/?country=INTL&state=&region=global_ilo#map) · On the page, select **Login For Demo Prototype** to enter.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/KILLERxPC/ThermoSentinel)

The demo displays simulated readings, not live sensor or clinical data. To create your own hosted copy, sign in to Render, connect GitHub, and select the free service in the deployment review. Free services sleep after 15 minutes without traffic and can take about a minute to wake up.

---
## 3. Supported International Jurisdictions

Jurisdictions are defined cleanly as YAML profiles under [`config/regions/`](config/regions/) and loaded dynamically via [`thermosentinel/regions/registry.py`](thermosentinel/regions/registry.py):

| Region ID | Region | Currency | Regulatory Authority | Primary Heat Standard | Privacy Shield |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `global_ilo` | Global Multi-Climate Baseline | `USD ($)` | `ILO / ISO 7243` | ILO Convention No. 155 & ISO 7243 WBGT | Aggregate-Only `k >= 50` + OpenDP |
| `us_southwest` | Phoenix & Maricopa Corridor, USA | `USD ($)` | `US OSHA / NIOSH` | OSHA General Duty Sec. 5(a)(1) & OTM Heat | HIPAA Aggregation + OSHA Sec. 11(c) |
| `eu_mediterranean` | Andalusia & Mediterranean Corridor, EU | `EUR (€)` | `EU-OSHA / INSST` | EU Directive 89/391/EEC & Spanish RD 4/2023 | EU GDPR Art. 9 & 88 Aggregate Shield |
| `in_south` | Tamil Nadu Industrial Corridor, India | `INR (₹)` | `NDMA / TN DISH` | NDMA Heat Action Plan & Factories Act Sec. 19 | India DPDP Act 2023 Aggregate Shield |
| `ae_dubai` | Dubai & Northern Emirates, UAE | `AED` | `MOHRE / DHA` | UAE MOHRE Ministerial Resolution 44/2022 | UAE Decree-Law 33 Art. 13 & 45 (PDPL) |

---

## 4. System Architecture

```mermaid
flowchart TD
    subgraph SENSING ["1. Multi-Source Ingestion & Edge Sensing"]
        A1["ESP32 Sentinel Edge Node\n(DHT22 + DS18B20 Black Globe)"] -->|HTTP / JSON| B1["IoT Telemetry Gateway\n(/api/v1/sentinel/telemetry)"]
        A2["Open-Meteo ERA5 Reanalysis\n& Regional Weather Feeds"] --> B2["Environmental Ingestor"]
        A3["OpenAQ v3 PM10 / PM2.5\nParticulate Feeds"] --> B3["Air Quality Harmoniser"]
        A4["Clinical Panels & Demo Seeder\n(FHIR R4 / CSV / Demo Fixtures)"] --> B4["FHIR & Syndromic Pipeline"]
    end

    subgraph LAKEHOUSE ["2. Medallion Lakehouse & Privacy Layer"]
        B1 & B2 & B3 & B4 --> C1["Bronze Tier\n(Partitioned Parquet)"]
        C1 --> C2["Silver Tier\n(Uber H3 Resolution 7/8)"]
        C2 -->|Laplace DP eps=1.0| C3["Silver Suppressed Mart\n(k >= 50 Small-Cell Suppression)"]
        C2 --> C4["Gold Feature & Audit Marts\n(Alerts, Telemetry, View Audit)"]
    end

    subgraph ENGINES ["3. Analytics & Biophysical Engines (CPU-First)"]
        C4 --> D1["5-Layer Detection Pipeline\n(EARS C2, LightGBM Fusion, Conformal CI)"]
        C4 --> D2["Renal & ISO 7933 PHS\n(CKD-EPI 2021 eGFR, KDIGO AKI, Thermal Debt)"]
        C4 --> D3["Bayesian Deconvolution & Causal Demix\n(Weibull Lag + Multi-Signal Attribution)"]
        C4 --> D4["What-If & Policy Studio\n(Monte Carlo 90% CI + Statutory Replay)"]
    end

    subgraph DELIVERY ["4. Grounded AI, RBAC & 7-Section Command UI"]
        D1 & D2 & D3 & D4 --> E1["Fleet Staging & HL7 FHIR R4 Export"]
        D1 & D2 --> E2["CPU-First Copilot & FencedRAGValidator\n(template / ollama / llama_cpp / transformers)"]
        E2 --> E3["Multilingual Dispatch & Voice Intercom"]
        C3 & E1 & E2 --> E4["FastAPI Server + Safe-Harbor RBAC Firewall"]
    end
```

---

## 5. Setup & Quickstart Guide (CPU-First, No GPU Required)

### Prerequisites
- **Python `>= 3.10`** (`python3 --version`)
- Optional: **Docker & Docker Compose** for containerized deployment
- **No NVIDIA GPU or CUDA required.** All ML inference (`LightGBM`, `scikit-learn`, `statsmodels`, `SHAP`), biophysical simulations (`ISO 7933`, `CKD-EPI`, `Stull WBGT`), MIP dispatch, and Fenced Copilot run natively on CPU.

### Option A: Local Python Setup (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/KILLERxPC/Sovereign-Heat-Early-Warning-Occupational-Resilience-Platform.git
cd Sovereign-Heat-Early-Warning-Occupational-Resilience-Platform

# 2. Configure environment defaults
cp .env.example .env

# 3. Install core CPU-only dependencies into your virtual environment
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

> **Note:** If you already have the workspace wrapper `./bin/py`, you can run all CLI and `pytest` commands directly via `./bin/py` without creating a separate virtualenv.

### Option B: Launch the Web Command Center

#### 1. Interactive Demo Mode (Immediate Mock + Grounded Telemetry)
Populates all 7 views, international jurisdictions, virtual ESP32 escalations, and live dropout toggles offline:

```bash
THERMOSENTINEL_DEMO_MODE=true python3 -m thermosentinel serve --host 0.0.0.0 --port 8000
```

Open **`http://localhost:8000`** in your browser and click **Login For Demo Prototype** (`INTL-94821`) to enter the command center.

#### 2. Standard Production / Live Lakehouse Mode
```bash
THERMOSENTINEL_DEMO_MODE=false make serve
```

### Option C: Optional Local Neural LLM Backends

By default (`THERMOSENTINEL_LLM_BACKEND=template`), ThermoSentinel uses its fast zero-GPU deterministic grounded generation engine validated by `FencedRAGValidator`. To optionally enable neural generation locally:

- **External Ollama Server (CPU or GPU):**
  ```bash
  export OLLAMA_BASE_URL=http://localhost:11434
  export THERMOSENTINEL_LLM_BACKEND=ollama
  ```
- **Local PyTorch / HuggingFace / GGUF (`requirements-llm.txt`):**
  ```bash
  pip install -r requirements-llm.txt
  export THERMOSENTINEL_ENABLE_LOCAL_HF=true
  export THERMOSENTINEL_LLM_BACKEND=auto
  ```

### Option D: Docker Compose

```bash
# Builds lightweight CPU-first container (python:3.10-slim, demo mode enabled by default)
docker compose up -d

# Verify health endpoint
curl -s http://localhost:8000/api/v1/system/capabilities
```

FastAPI runs on port `8000` alongside an optional Caddy reverse-proxy service on ports `80`/`443` ([`docker-compose.yml`](docker-compose.yml)).

---

## 6. Consolidated 7-Section UI & Demo Walkthrough

The unified web interface ([`thermosentinel/api/static/index.html`](thermosentinel/api/static/index.html)) uses a clean high-contrast minimal layout organized into **7 top-level sections**:

| # | Section | Subtabs & Anchors | Key Capabilities |
| :-: | :--- | :--- | :--- |
| **01** | **Situation Map** | `#map` | Regional risk banner, 4 summary KPIs, 24h/7d/30d exposure trend chart, interactive geographic SVG radar, priority worksites table, and intervention preview. |
| **02** | **Alerts & Dispatch** | `#inbox`, `#dispatch`, `#employer` | Alert Inbox with conformal CI & Evidence Cards, MIP cooling fleet & EMS route optimizer with FHIR `Task` download, and Employer Safety View with Safe-Harbor `k >= 50` firewall probes. |
| **03** | **Sentinel Hardware** | `#sentinel` | Live ESP32 fleet telemetry table, digital twin chassis + `BOOT` ack simulation, microclimate hotspot comparison, and 5-fold CV WBGT bias correction curve. |
| **04** | **Clinical Analytics** | `#phs`, `#compound`, `#renal`, `#causal`, `#nabidh` | ISO 7933:2004 heat strain & 72h thermal debt, Heat + PM10 compound hazard matrix, CKD-EPI eGFR/AKI trajectories (`+11.5d` lead), Bayesian deconvolution & causal demix, and HL7 FHIR R4 bundle inspector. |
| **05** | **Copilot & Comms** | `#copilot`, `#jais`, `#intercom` | Grounded Q&A Copilot + live Executive Action Dossier + filterable Statutory Codex, multilingual broadcast card & smartphone preview, and hands-free frontline voice intercom. |
| **06** | **Policy & Simulators** | `#policystudio`, `#whatif`, `#impact`, `#timemachine` | Statutory amendment counterfactual simulator, stochastic What-If tornado/exposure analyzer, Health Impact ROI sensitivity heatmap + policy briefs, and Time Machine zero-hindsight replay. |
| **07** | **System & Privacy** | `#health`, `#safeharbor`, `#audit` | Multi-feed Data Quality monitor with interactive stream dropout toggles, Safe-Harbor disciplinary query `HTTP 403` defense tester + `k`-anonymity risk meter, and immutable audit ledger. |

### Built-In Guided Demo Bar (`THERMOSENTINEL_DEMO_MODE=true`)
Use the top **DEMO** control bar (`< Prev` / `Next >`, `Step Sensor`, `Reset`) or press **`Ctrl/Cmd + K`** (Command Palette) to walk through the 6 pre-configured story beats:
1. `Global Baseline Overview` (`global_ilo`)
2. `Virtual Sentinel Node Heat Spike` (live `SENT-GLB-01` Alert escalation)
3. `Clinical Stream Dropout & Anti-Fatigue Gating` (`health`)
4. `US Southwest Jurisdiction & OSHA Cohort Safety` (`us_southwest` / `$ USD`)
5. `CPU-Only Zero-Hallucination Copilot & EU Compliance` (`eu_mediterranean` / `€ EUR`)
6. `Counterfactual ROI & Multi-Language Dispatch` (`in_south` / `₹ INR`)

---

## 7. Sentinel ESP32 IoT Hardware Node

[`hardware/sentinel_node/`](hardware/sentinel_node/) provides Arduino sketches and schematics for physical black-globe WBGT field nodes:

| Component | ESP32 Pin | Function | Electrical Spec |
| :--- | :--- | :--- | :--- |
| **DHT22** | `GPIO 4` | Ambient Temp (`Ta`) & Relative Humidity (`RH`) | `3.3V`, `4.7kΩ` pull-up |
| **DS18B20** | `GPIO 18` | Black-Globe Radiant Temp (`Tg`) | `3.3V`, `4.7kΩ` pull-up |
| **Red LED** | `GPIO 25` | Emergency Alert / Midday Ban Flash | `220Ω` series resistor |
| **Blue LED** | `GPIO 26` | Warning Tier / Hydration Advisory | `220Ω` series resistor |
| **Green LED** | `GPIO 27` | Safe Operational Tier | `220Ω` series resistor |
| **BOOT Switch** | `GPIO 0` | On-site Supervisor Acknowledgment Receipt | Active LOW (`INPUT_PULLUP`) |

1. Open [`hardware/sentinel_node/sentinel_rgb_led_node.ino`](hardware/sentinel_node/sentinel_rgb_led_node.ino) in Arduino IDE (`ESP32 Dev Module`).
2. Install `DHT sensor library`, `OneWire`, `DallasTemperature`, and `ArduinoJson`.
3. Configure `WIFI_SSID`, `WIFI_PASSWORD`, `THERMOSENTINEL_API_BASE`, and `X-Sentinel-Key` in [`hardware/sentinel_node/config.h`](hardware/sentinel_node/config.h).
4. Or test without physical hardware using [`hardware/replay/replay_trace.py`](hardware/replay/replay_trace.py) or the **Step Sensor** button in Demo Mode.

---

## 8. CLI Reference & Cloud Deployment

Inspect all 35+ CLI commands with `python3 -m thermosentinel --help` (or via [`Makefile`](Makefile)):

```bash
# Ingest & harmonise regional lakehouse tables
./bin/py -m thermosentinel backfill --years 1.0 --region global_ilo --seed 42
./bin/py -m thermosentinel harmonise --region global_ilo

# Run detection, validation, bias correction & governance checks
./bin/py -m thermosentinel detect --start-date 2024-01-01 --end-date 2026-10-31 --evaluate
./bin/py -m thermosentinel validate --seed 42 --n-injections 100 --out-dir validation
./bin/py -m thermosentinel biascorrect
./bin/py -m thermosentinel governance

# Run clinical / simulator tools directly from terminal
./bin/py -m thermosentinel phs --air-temp 43.5 --rh 65 --activity heavy_rigging
./bin/py -m thermosentinel whatif --site SITE-GLB-01 --action shade_15min_rest --workforce 1000
./bin/py -m thermosentinel timemachine --event pnw_2021
```

### Cloud Deployment Scripts
- **Azure Container Apps (`$0` Student Tier):** See [`infra/deploy_student.sh`](infra/deploy_student.sh), [`infra/main.bicep`](infra/main.bicep), and [`docs/azure_student_deployment.md`](docs/azure_student_deployment.md).
- **AWS Free Tier / EC2:** See [`infra/deploy_aws.sh`](infra/deploy_aws.sh), [`infra/ec2_user_data.sh`](infra/ec2_user_data.sh), and [`docs/aws_free_tier_deployment.md`](docs/aws_free_tier_deployment.md).

---

## 9. Automated Verification & Test Suite

The repository includes **284 automated tests** across 49 test modules (unit, privacy RBAC, clinical physiology, time-machine zero-leakage, international regions, CPU-first inference fallback, and Demo Mode):

```bash
# Run complete test suite
./bin/py -m pytest tests/ -v -o cache_dir=/tmp/thermosentinel_pytest_cache
```

Latest verified suite result: **`284 passed`** (`.github/workflows/ci.yml` executes governance, Sentinel, FHIR interop, Safe-Harbor privacy, differential privacy, CPU/regional, demo mode, and full regression checks on pushes/PRs).

---

## 10. Repository Structure

```
thermosentinel-platform/
├── .env.example                 # CPU-first, demo mode, region & Sentinel key template
├── .github/workflows/ci.yml     # GitHub Actions CI suite (Python 3.10)
├── Dockerfile                   # Lightweight CPU-only multi-stage runtime image
├── docker-compose.yml           # FastAPI + Caddy reverse proxy stack
├── Caddyfile                    # Caddy routing configuration
├── Makefile                     # Task shortcuts (serve, backfill, validate, test, docker)
├── pyproject.toml               # Package metadata & thermosentinel CLI entrypoint
├── requirements.txt             # Core CPU-only Python dependencies (no GPU/CUDA)
├── requirements-llm.txt         # Optional PyTorch / Transformers / llama.cpp backends
├── config/
│   ├── assumptions.yaml         # Epidemiological & economic assumption parameters
│   └── regions/                 # 5 jurisdiction configs (global_ilo, us_southwest, eu_mediterranean, in_south, ae_dubai)
├── docs/                        # Architecture, DPIA, model card, datasheets, updated screenshots
├── hardware/                    # ESP32 sketches, wiring diagram & hardware trace replay
├── infra/                       # Azure Bicep & AWS deployment scripts
├── playbooks/                   # Occupational heat-response playbooks
├── thermosentinel/
│   ├── api/                     # FastAPI app, RBAC, audit, demo/map/employer services, static UI
│   ├── bias_correction/         # Time-blocked CV WBGT calibration engine
│   ├── biomarkers/              # CKD-EPI 2021 eGFR & KDIGO AKI screening
│   ├── cli/                     # Unified CLI orchestrator
│   ├── copilot/                 # Statutory codex, RAG retriever, dossier generator, fenced validation
│   ├── decision/                # Evidence cards, RACI matrix, dispatch optimizer, narratives
│   ├── demo/                    # 6 interactive story beats & offline demo seeder
│   ├── detection/               # 5-layer aberration/exposure/fusion detection pipeline
│   ├── governance/              # Responsible AI & equity scorecard
│   ├── harmonisation/           # H3 spatial indexing, Laplace DP, k-anonymity suppression
│   ├── hazard/                  # Heat + PM10 compound synergy engine
│   ├── impact/                  # Resilience ROI & policy brief calculator
│   ├── ingestion/               # Open-Meteo, OpenAQ, OSHA, CDC NSSP, openFDA, Sentinel ingestion
│   ├── interop/                 # HL7 FHIR R4 adapter, SFTP/CSV, drift monitor
│   ├── llm/                     # CPU-first pluggable LLM backend, voice intercom & Jais dispatch
│   ├── nlp/                     # Incident narrative classifier & anonymizer
│   ├── physiology/              # ISO 7933:2004 Predicted Heat Strain & 72h thermal debt
│   ├── privacy/                 # Safe-Harbor worker shield & re-identification auditor
│   ├── regions/                 # International jurisdiction registry & currency formatter
│   ├── simulator/               # Synthetic outbreak & defect generator
│   ├── spatial/                 # Weibull spatio-temporal Bayesian deconvolution
│   ├── storage/                 # Bronze & Silver Lakehouse Parquet stores
│   ├── timemachine/             # Zero-hindsight historical replay engine
│   ├── validation/              # Injection benchmark, AMOC & HTML validation reports
│   └── whatif/                  # Stochastic What-If & policy amendment simulator
├── tests/                       # 49 test files (284 passing tests)
└── validation/                  # Generated HTML benchmark & Time Machine reports
```

---

*ThermoSentinel — International Workforce Heat & Multi-Hazard Early Warning Platform.*

