"""
International Statutory and Regulatory Knowledge Codex.
Stores structured occupational heat decrees, ISO/ILO standards, regional safety
statutes, and public health emergency protocols across supported jurisdictions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class StatutoryArticle:
    """A specific statutory article or standard section with legal citation."""
    jurisdiction: str
    authority: str
    instrument: str
    article_number: str
    title: str
    legal_text: str
    mandatory_actions: List[str]
    applicability: str
    penalties: Optional[str] = None
    citation: str = ""
    region_ids: List[str] = field(default_factory=lambda: ["global_ilo"])

    def to_dict(self) -> Dict[str, Any]:
        """Convert article to JSON-serializable dictionary."""
        return {
            "jurisdiction": self.jurisdiction,
            "authority": self.authority,
            "instrument": self.instrument,
            "article_number": self.article_number,
            "title": self.title,
            "legal_text": self.legal_text,
            "mandatory_actions": self.mandatory_actions,
            "applicability": self.applicability,
            "penalties": self.penalties,
            "citation": self.citation,
            "region_ids": self.region_ids,
        }


# 1. GLOBAL / INTERNATIONAL BENCHMARKS (ILO & ISO)
GLOBAL_ILO_ISO_STANDARDS: List[StatutoryArticle] = [
    StatutoryArticle(
        jurisdiction="International (ILO / ISO)",
        authority="International Labour Organization (ILO) & ISO TC 159",
        instrument="ILO Convention No. 155 & ISO 7243 WBGT Standard",
        article_number="Article 16 / ISO 7243 Sec. 4",
        title="WBGT Thermal Thresholds & Preventive Work-Rest Schedules",
        legal_text=(
            "Employers must assess occupational heat exposure using the Wet-Bulb Globe Temperature (WBGT) "
            "index and enforce graduated rest-recovery cycles once WBGT exceeds 28.0°C (caution) and 32.0°C (high danger). "
            "Workers removing themselves from imminent heat danger are protected from disciplinary action under Art. 19(f)."
        ),
        mandatory_actions=[
            "WBGT >= 28.0°C: Enforce shaded 15-minute rest rotations per hour and supply chilled electrolyte water.",
            "WBGT >= 32.0°C: Restrict direct solar exertion and deploy mobile cooling shelters and hydration stations.",
            "Guarantee zero disciplinary retaliation for heat-illness reporting or preventive rest breaks.",
        ],
        applicability="All outdoor construction, maritime, agriculture, and industrial operations globally.",
        penalties="Mandatory work-stoppage compliance orders and statutory labour inspection penalties.",
        citation="ILO Convention No. 155 (Art. 16 & 19f) / ISO 7243:2017",
        region_ids=["global_ilo", "us_southwest", "eu_mediterranean", "in_south", "ae_dubai"],
    ),
]

# 2. UNITED STATES (OSHA / NIOSH)
OSHA_HEAT_STANDARDS: List[StatutoryArticle] = [
    StatutoryArticle(
        jurisdiction="United States (Federal / State OSHA)",
        authority="Occupational Safety and Health Administration (OSHA)",
        instrument="OSHA Technical Manual (OTM) Section III: Chapter 4",
        article_number="Section 4.1",
        title="Work/Rest Regimens Based on Environmental WBGT",
        legal_text=(
            "When Wet Bulb Globe Temperature (WBGT) exceeds 32.2°C (90°F) for moderate to heavy metabolic work, "
            "a work/rest cycle of 50% work / 50% rest (30 minutes rest per hour) must be enforced. When WBGT "
            "exceeds 33.5°C, work should be limited to 25% work / 75% rest (45 minutes rest per hour) or halted."
        ),
        mandatory_actions=[
            "WBGT 28.0°C–31.0°C: Continuous work with 15 minutes rest per hour under shade.",
            "WBGT 31.1°C–32.2°C: 45 minutes work / 15 minutes rest per hour.",
            "WBGT 32.3°C–33.5°C: 30 minutes work / 30 minutes rest per hour.",
            "WBGT > 33.5°C: Stoppage of un-mitigated heavy manual labor.",
        ],
        applicability="General Duty Clause Section 5(a)(1) enforcement for high heat index environments.",
        penalties="OSHA serious violation penalties up to USD 16,131 and willful citations up to USD 161,323.",
        citation="OSHA Technical Manual (OTM) Sec. III Ch. 4 (OSHA-3151)",
        region_ids=["us_southwest", "global_ilo"],
    ),
    StatutoryArticle(
        jurisdiction="United States (Federal / State OSHA)",
        authority="Occupational Safety and Health Administration (OSHA)",
        instrument="OSHA Technical Manual (OTM) Section III: Chapter 4",
        article_number="Section 4.2",
        title="Two-Person Buddy System & Heat Stroke Emergency Triage",
        legal_text=(
            "Workers must operate under a paired buddy system to monitor signs of confusion, irrational behavior, "
            "slurred speech, or lack of sweating. Heat stroke is a medical emergency requiring immediate active "
            "cooling (cold-water immersion or ice packs on neck/groin) and rapid paramedic evacuation."
        ),
        mandatory_actions=[
            "Assign every outdoor worker a safety buddy; conduct mandatory mutual checks every 30 minutes.",
            "At first sign of confusion or ataxia: call 911 (or local emergency dispatch) immediately.",
            "Initiate rapid aggressive cooling before ambulance arrival (ice sheets or water dousing).",
        ],
        applicability="All high-thermal stress occupational settings.",
        citation="OSHA Heat Stress Directive (OTM Sec. III Ch. 4.2)",
        region_ids=["us_southwest", "global_ilo"],
    ),
]

# 3. EUROPEAN UNION (EU-OSHA / SPANISH ROYAL DECREE-LAW 4/2023)
EU_HEAT_STANDARDS: List[StatutoryArticle] = [
    StatutoryArticle(
        jurisdiction="European Union (Spain / Mediterranean)",
        authority="EU-OSHA & Spanish Labour and Social Security Inspectorate (ITSS)",
        instrument="EU Framework Directive 89/391/EEC & Spanish Royal Decree-Law 4/2023",
        article_number="Sole Transitional Provision / Art. 6",
        title="Mandatory Adaptation of Outdoor Work Hours Under Extreme Heat Alerts",
        legal_text=(
            "Employers must adapt working conditions, including reducing or modifying daily shift schedules, "
            "whenever meteorological authorities issue orange or red extreme-temperature advisories and other "
            "collective preventive measures cannot guarantee worker health and safety."
        ),
        mandatory_actions=[
            "Halt or reschedule unshaded outdoor physical labor during peak 13:00–17:00 advisory windows.",
            "Provide shaded air-cooled recovery areas, cold water, and 15-minute hourly hydration breaks.",
            "Process occupational health metrics strictly in GDPR Art. 88 aggregate form.",
        ],
        applicability="All outdoor construction, agriculture, and municipal workers across EU Member States.",
        penalties="ITSS administrative sanctions from EUR 2,451 up to EUR 49,180 for severe OSH breaches.",
        citation="EU Directive 89/391/EEC & Real Decreto-ley 4/2023 (BOE-A-2023-11187)",
        region_ids=["eu_mediterranean"],
    ),
]

# 4. INDIA (NDMA HEAT ACTION PLAN & FACTORIES ACT)
INDIA_HEAT_STANDARDS: List[StatutoryArticle] = [
    StatutoryArticle(
        jurisdiction="India (Federal / Tamil Nadu)",
        authority="National Disaster Management Authority (NDMA) & State DISH",
        instrument="NDMA Heat Action Plan Guidelines & Factories Act 1948",
        article_number="Sections 19 & 42 / HAP Sec. 4",
        title="Mandatory Cool Drinking Water, Shaded Rest & Peak Afternoon Rescheduling",
        legal_text=(
            "Employers and project contractors must supply cool drinking water points fortified with ORS, "
            "erect shaded rest shelters on site, and stagger heavy outdoor construction and port shifts outside "
            "peak afternoon thermal windows (12:00 PM – 3:30 PM) during Heat Wave Alerts."
        ),
        mandatory_actions=[
            "Maintain cool potable drinking water and ORS electrolyte stations within 50m of work zones.",
            "Enforce shaded 15-minute rest rotations and reschedule heavy rigging outside 12:00–15:30.",
            "Activate 108 emergency ambulance liaison for any acute heat syncope or hyperthermia signs.",
        ],
        applicability="Factories, ports, construction estates, and outdoor industrial sites across India.",
        penalties="Statutory stop-work directives and Factories Act Sec. 92 compliance penalties.",
        citation="NDMA National Heat Wave Guidelines (2019) & Factories Act 1948 Sec. 19",
        region_ids=["in_south"],
    ),
]

# 5. UAE (MOHRE MINISTERIAL RESOLUTION NO. 44 OF 2022 & DCAS)
UAE_MOHRE_RESOLUTION_44_2022: List[StatutoryArticle] = [
    StatutoryArticle(
        jurisdiction="United Arab Emirates (Federal)",
        authority="Ministry of Human Resources and Emiratisation (MOHRE)",
        instrument="Ministerial Resolution No. 44 of 2022",
        article_number="Article 1",
        title="Mandatory Midday Work Ban (Summer Prohibition)",
        legal_text=(
            "Prohibits any work performed under direct sunlight and in open-air places from "
            "12:30 PM to 3:00 PM daily, effective from 15 June to 15 September annually. "
            "Daily working hours shall not exceed eight hours for morning, evening, or split shifts."
        ),
        mandatory_actions=[
            "Halt all outdoor activities under direct sunlight between 12:30 PM and 3:00 PM.",
            "Display the daily work schedule prominently in Arabic and languages understood by the workers.",
            "Maintain total shift hours within 8 hours per day, compensating any overtime under UAE Labor Law.",
        ],
        applicability="All private sector outdoor construction, industrial, and logistics operations in the UAE.",
        penalties="Fines of AED 5,000 per violating worker up to a maximum of AED 50,000 per employer.",
        citation="MOHRE Ministerial Resolution No. 44 of 2022, Article 1 (UAE Federal Law No. 33 of 2021)",
        region_ids=["ae_dubai"],
    ),
    StatutoryArticle(
        jurisdiction="United Arab Emirates (Federal)",
        authority="Ministry of Human Resources and Emiratisation (MOHRE)",
        instrument="Ministerial Resolution No. 44 of 2022",
        article_number="Article 2",
        title="Employer Welfare, Hydration & Shade Obligations",
        legal_text=(
            "Employers are legally obligated to provide a fully shaded resting area equipped with cooling "
            "devices, adequate cold potable water with electrolyte minerals approved by local authorities, "
            "first-aid kits on-site, and dedicated medical triage capabilities."
        ),
        mandatory_actions=[
            "Provide shaded rest shelters with high-velocity air-cooling devices or evaporative misting.",
            "Provide unlimited cold potable water fortified with oral rehydration salts (ORS) / electrolytes.",
            "Ensure certified on-site occupational first-aiders and emergency heat triage kits are present.",
            "Grant immediate shaded resting breaks whenever workers exhibit dizziness or thermal distress.",
        ],
        applicability="All outdoor and high-temperature work environments across all Emirates.",
        penalties="Administrative sanctions, facility classification downgrades, and site stop-work orders.",
        citation="MOHRE Ministerial Resolution No. 44 of 2022, Article 2",
        region_ids=["ae_dubai"],
    ),
    StatutoryArticle(
        jurisdiction="United Arab Emirates (Federal)",
        authority="Ministry of Human Resources and Emiratisation (MOHRE)",
        instrument="Ministerial Resolution No. 44 of 2022",
        article_number="Article 3",
        title="Exceptional Technical Works & Continuous Pour Exemptions",
        legal_text=(
            "Exemptions from the midday stoppage apply only to works which for technical reasons must continue "
            "uninterrupted (e.g., major concrete pouring, asphalt road paving, repairing water/electricity lines, "
            "and unclogging sewage pipes). For exempted works, employers must provide continuous cold hydration, "
            "cooling equipment, and rotating worker shifts."
        ),
        mandatory_actions=[
            "File formal permit notification with municipal authorities for continuous concrete or asphalt works.",
            "Deploy rotating micro-shifts (maximum 30 minutes continuous exposure followed by 15 minutes shaded cooling).",
            "Station mobile air-conditioned cooling buses and paramedic standby directly adjacent to work faces.",
        ],
        applicability="Critical infrastructure maintenance and uninterrupted technical construction operations.",
        penalties="Revocation of exemption permit and legal prosecution if thermal illness occurs without precautions.",
        citation="MOHRE Ministerial Resolution No. 44 of 2022, Article 3",
        region_ids=["ae_dubai"],
    ),
]

DCAS_EMERGENCY_PROTOCOLS: List[StatutoryArticle] = [
    StatutoryArticle(
        jurisdiction="Dubai (Emirate)",
        authority="Dubai Corporation for Ambulance Services (DCAS)",
        instrument="Mass Occupational Thermal Response Protocol (SOP-DCAS-H04)",
        article_number="SOP-DCAS-H04",
        title="High Heat Warning Pre-Staging & Mobile Paramedic Positioning",
        legal_text=(
            "Upon issuance of an official Heat Cluster Warning or Tier-2 Thermal Alert for industrial clusters "
            "exceeding 1,000 workers, DCAS activates Stage-1 Pre-Positioning: designating nearest rapid response "
            "ambulance units to hold station within 4.0 km of the cluster centroid with dedicated IV cooling packs."
        ),
        mandatory_actions=[
            "Designate primary rapid response ambulance unit to standby station.",
            "Prime vehicle IV fluid chilling chambers to 4°C for aggressive cold saline infusion.",
            "Establish direct radio communication link between site safety director and DCAS dispatch control.",
        ],
        applicability="Major industrial clusters (Jebel Ali, Al Quoz, Dubai South, Ras Al Khor).",
        citation="DCAS Emergency Pre-Staging Directive SOP-DCAS-H04",
        region_ids=["ae_dubai"],
    ),
]


class StatutoryCodex:
    """Query engine for international and jurisdiction-specific statutory decrees and protocols."""

    def __init__(self, region_key: Optional[str] = None):
        from thermosentinel.regions import resolve_region_id

        self.region_id = resolve_region_id(region_key) if region_key else None
        self.articles: List[StatutoryArticle] = (
            UAE_MOHRE_RESOLUTION_44_2022
            + OSHA_HEAT_STANDARDS
            + EU_HEAT_STANDARDS
            + INDIA_HEAT_STANDARDS
            + GLOBAL_ILO_ISO_STANDARDS
            + DCAS_EMERGENCY_PROTOCOLS
        )

    def get_articles_for_region(self, region_key: Optional[str] = None) -> List[StatutoryArticle]:
        from thermosentinel.regions import resolve_region_id

        rid = resolve_region_id(region_key or self.region_id)
        regional = [a for a in self.articles if rid in a.region_ids]
        return regional or self.articles

    def search_codex(
        self,
        query: str,
        limit: int = 3,
        region_key: Optional[str] = None,
    ) -> List[StatutoryArticle]:
        """Performs keyword and jurisdiction-aware scoring over statutory articles."""
        from thermosentinel.regions import resolve_region_id

        rid = resolve_region_id(region_key or self.region_id) if (region_key or self.region_id) else None
        q_lower = query.lower()
        scored_articles: List[tuple[float, StatutoryArticle]] = []

        keywords_map = {
            "midday": ["midday", "12:30", "13:00", "ban", "prohibition", "summer", "resolution 44", "decree-law 4/2023"],
            "shade": ["shade", "cooling", "rest", "welfare", "shelter"],
            "water": ["water", "hydration", "electrolyte", "ors", "salts", "potable"],
            "exemption": ["exemption", "concrete", "asphalt", "pour", "continuous", "technical"],
            "osha": ["osha", "work/rest", "regimen", "buddy", "otm", "911"],
            "eu": ["gdpr", "89/391", "itss", "4/2023", "112", "europe"],
            "india": ["ndma", "factories act", "108", "hap"],
            "dcas": ["dcas", "ambulance", "paramedic", "pre-staging", "emergency", "998"],
            "penalty": ["penalty", "fine", "5000", "50000", "violation", "sanction", "16,131"],
            "renal": ["renal", "kidney", "hydration", "urine", "egfr", "kdigo"],
        }

        for article in self.articles:
            score = 0.0
            if rid and rid in article.region_ids:
                # Prefer articles native to the active jurisdiction
                score += 6.0 if article.region_ids[0] == rid else 2.5

            text_corpus = (
                f"{article.title} {article.legal_text} {article.instrument} "
                f"{' '.join(article.mandatory_actions)} {article.applicability} {article.citation}"
            ).lower()

            if any(term in q_lower for term in [article.article_number.lower(), article.title.lower()]):
                score += 10.0

            for _, kws in keywords_map.items():
                if any(kw in q_lower for kw in kws):
                    for kw in kws:
                        if kw in text_corpus:
                            score += 2.0

            q_tokens = [t for t in q_lower.split() if len(t) > 3]
            for tok in q_tokens:
                if tok in text_corpus:
                    score += 1.0

            if score > 0.0:
                scored_articles.append((score, article))

        scored_articles.sort(key=lambda x: x[0], reverse=True)
        if scored_articles:
            return [art for _, art in scored_articles[:limit]]
        return self.get_articles_for_region(rid)[:limit] if rid else self.articles[:limit]

    def get_all_articles(self, region_key: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns structured articles (filtered to region if specified)."""
        arts = self.get_articles_for_region(region_key) if (region_key or self.region_id) else self.articles
        return [
            {
                "jurisdiction": a.jurisdiction,
                "authority": a.authority,
                "instrument": a.instrument,
                "article": a.article_number,
                "title": a.title,
                "legal_text": a.legal_text,
                "mandatory_actions": a.mandatory_actions,
                "penalties": a.penalties or "N/A",
                "citation": a.citation,
                "region_ids": a.region_ids,
            }
            for a in arts
        ]
