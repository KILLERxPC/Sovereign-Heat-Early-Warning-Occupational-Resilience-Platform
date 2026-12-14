"""
International Tri-Vector RAG Retriever for ThermoSentinel Copilot.
Combines query intent classification, jurisdiction-aware statutory retrieval,
and live Lakehouse surveillance context matching across any RegionProfile.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional

from thermosentinel.copilot.context_builder import LiveSiteSurveillanceContext, LiveSurveillanceContextBuilder
from thermosentinel.copilot.statutory_codex import StatutoryArticle, StatutoryCodex
from thermosentinel.regions.registry import get_region_registry


class CopilotIntent(str, Enum):
    """Classified domain of the user's operational or regulatory question."""
    REGULATORY_COMPLIANCE = "regulatory_compliance"
    ALERT_EXPLANATION = "alert_explanation"
    OPERATIONAL_INTERVENTION = "operational_intervention"
    FLEET_LOGISTICS = "fleet_logistics"
    CLINICAL_RENAL = "clinical_renal"
    ACTION_PLAN = "action_plan"
    GREETING = "greeting"
    CONVERSATIONAL = "conversational"
    CLINICAL_EDUCATION = "clinical_education"
    FIRST_AID = "first_aid"
    PLATFORM_GUIDANCE = "platform_guidance"
    FOLLOW_UP_ELABORATION = "follow_up_elaboration"
    GENERAL_OVERVIEW = "general_overview"


@dataclass
class RetrievedContextPacket:
    """Consolidated retrieval packet ready for zero-hallucination inference."""
    intent: CopilotIntent
    user_query: str
    target_site_id: str
    target_site_name: str
    live_context: LiveSiteSurveillanceContext
    statutory_articles: List[StatutoryArticle]
    citations: List[str]
    retrieval_confidence: float

    def format_prompt_context(self) -> str:
        """Formats the retrieved packet into structured, grounded context."""
        ctx_md = self.live_context.format_as_ground_truth_markdown()
        statutory_text = "\n\n".join([
            f"#### [{art.authority}] {art.instrument} - {art.article_number}: {art.title}\n"
            f"- **Legal Mandate:** {art.legal_text}\n"
            f"- **Required Actions:** {'; '.join(art.mandatory_actions)}\n"
            f"- **Statutory Penalties:** {art.penalties or 'None stated'}\n"
            f"- **Citation:** {art.citation}"
            for art in self.statutory_articles
        ])
        return (
            f"=== RETRIEVED GROUND TRUTH (DO NOT INVENT UNSTATED FACTS) ===\n\n"
            f"{ctx_md}\n\n"
            f"### APPLICABLE STATUTORY ARTICLES & REGULATORY FRAMEWORKS:\n"
            f"{statutory_text}\n\n"
            f"=== END GROUND TRUTH ==="
        )

    def format_compact_prompt_context(self) -> str:
        """Formats the retrieved packet into a concise prompt optimized for CPU or GPU inference."""
        ctx = self.live_context
        art = self.statutory_articles[0] if self.statutory_articles else None
        art_mandate = (
            f"{art.instrument} {art.article_number} ({', '.join(art.mandatory_actions)}. Penalties: {art.penalties or 'N/A'})"
            if art
            else f"{ctx.primary_statute}"
        )

        if self.intent in (CopilotIntent.GREETING, CopilotIntent.CONVERSATIONAL):
            return (
                f"Active Worksite: {ctx.site_name} ({ctx.site_id}, {ctx.region_name}) on {ctx.target_date}. "
                f"Live Thermal Status: Peak WBGT {ctx.current_wbgt_c}°C ({ctx.alert_tier.upper()} Tier, {round(ctx.calibrated_probability * 100, 1)}% risk). "
                f"Workforce: {ctx.workforce_size:,} workers. "
                f"Fleet Readiness: {ctx.cooling_buses_needed} cooling buses, {ctx.misting_trailers_needed} misting trailers, {ctx.potable_water_tons:.1f}t water from {ctx.nearest_depot}. "
                f"Clinical: Mean eGFR {ctx.mean_egfr:.1f} mL/min, dehydration {ctx.dehydration_rate_pct:.1f}%, KDIGO Stage 1: {ctx.kdigo_stage1_rate_per_1k:.1f}/1,000. "
                f"Governing Standard: {art_mandate}."
            )
        if self.intent == CopilotIntent.ACTION_PLAN:
            return (
                f"Master Operational Heat Safety Plan for {ctx.site_name} ({ctx.site_id}) on {ctx.target_date}. "
                f"Peak WBGT: {ctx.current_wbgt_c}°C ({ctx.alert_tier.upper()} Tier, {round(ctx.calibrated_probability * 100, 1)}% risk). "
                f"Workforce: {ctx.workforce_size:,} workers. "
                f"Logistics readiness: {ctx.cooling_buses_needed} cooling buses, {ctx.misting_trailers_needed} misting trailers, "
                f"{ctx.potable_water_tons:.1f} tons potable water from {ctx.nearest_depot} ({ctx.depot_transit_minutes} min transit). "
                f"Statutory Mandate: {art_mandate}."
            )
        if self.intent == CopilotIntent.CLINICAL_EDUCATION:
            return (
                f"Clinical thermal physiology domain: Heat strain vs stroke, hydration guidelines (250 mL chilled water every 15-20 min), "
                f"WBGT index combining ambient, humidity, radiant heat and wind (ISO 7243/7933). "
                f"Active Site State: {ctx.site_name} (WBGT {ctx.current_wbgt_c}°C, eGFR {ctx.mean_egfr:.1f} mL/min, dehydration {ctx.dehydration_rate_pct:.1f}%)."
            )
        if self.intent == CopilotIntent.FIRST_AID:
            return (
                f"Frontline emergency first-aid protocols: immediate shade, active cooling (cold towels, ice packs to neck/armpits/groin), "
                f"oral rehydration salts (ORS) if conscious, elevation of feet 20-30 cm, and {ctx.emergency_service_name} ({ctx.emergency_number}) dispatch. "
                f"Active Site Monitored: {ctx.site_name} ({ctx.alert_tier.upper()} Tier, {ctx.workforce_size:,} workers)."
            )
        if self.intent == CopilotIntent.PLATFORM_GUIDANCE:
            return (
                f"ThermoSentinel Health Early Warning Platform: Sentinel Edge IoT hardware twins, Medallion Lakehouse telemetry, "
                f"ISO 7933 PHS thermal strain, KDIGO renal biomarker surveillance, and multi-jurisdiction statutory codex ({ctx.authority_short}). "
                f"Active Site: {ctx.site_name} ({ctx.site_id})."
            )
        if self.intent == CopilotIntent.FOLLOW_UP_ELABORATION:
            delta_part = f" In-situ sensor delta: {ctx.microclimate_delta_c:+.1f}°C." if ctx.microclimate_delta_c is not None else ""
            return (
                f"Comprehensive thermal, clinical, and regulatory deep-dive for {ctx.site_name} ({ctx.site_id}) on {ctx.target_date}. "
                f"Peak WBGT: {ctx.current_wbgt_c}°C ({ctx.alert_tier.upper()} Tier, probability {round(ctx.calibrated_probability * 100, 1)}%). "
                f"Workforce: {ctx.workforce_size:,} workers.{delta_part} "
                f"Logistics: {ctx.cooling_buses_needed} cooling buses, {ctx.misting_trailers_needed} misting trailers, {ctx.potable_water_tons:.1f}t water from {ctx.nearest_depot}. "
                f"Clinical: eGFR {ctx.mean_egfr:.1f} mL/min, dehydration {ctx.dehydration_rate_pct:.1f}%, KDIGO Stage 1: {ctx.kdigo_stage1_rate_per_1k:.1f}/1,000. "
                f"Statutory Mandate: {art_mandate}."
            )

        return (
            f"Site: {ctx.site_name} ({ctx.site_id}, {ctx.region_name}) on {ctx.target_date}. "
            f"Peak WBGT: {ctx.current_wbgt_c}°C. Alert Tier: {ctx.alert_tier.upper()} ({round(ctx.calibrated_probability * 100, 1)}% probability). "
            f"3-Day WBGT Forecast Max: {ctx.forecast_3d_wbgt_max_c}°C. Workforce: {ctx.workforce_size:,} workers. "
            f"Primary Driver: {ctx.primary_signal_driver} (environmental SHAP={ctx.shap_attributions.get('environmental', 1.15)}, clinical SHAP={ctx.shap_attributions.get('clinical', 2.10)}). "
            f"Fleet: {ctx.cooling_buses_needed} cooling buses, {ctx.misting_trailers_needed} misting trailers, {ctx.potable_water_tons:.1f}t water from {ctx.nearest_depot} ({ctx.depot_transit_minutes} min transit). "
            f"Renal: {ctx.screened_workers} workers screened, mean eGFR {ctx.mean_egfr:.1f} mL/min, dehydration {ctx.dehydration_rate_pct:.1f}%, KDIGO Stage 1: {ctx.kdigo_stage1_rate_per_1k:.1f}/1,000 (+{ctx.renal_advance_lead_time_days:.1f} days lead window). "
            f"Statutory Mandate: {art_mandate}."
        )


class SovereignRAGRetriever:
    """Retrieves relevant legal articles, playbooks, and live Lakehouse telemetry."""

    def __init__(self, region_key: Optional[str] = None):
        self.registry = get_region_registry()
        self.region_key = self.registry.resolve_id(region_key) if region_key else None
        self.codex = StatutoryCodex(region_key=self.region_key)
        self.context_builder = LiveSurveillanceContextBuilder(region_key=self.region_key)

    def _match_site_from_query(self, q_lower: str) -> Optional[str]:
        """Dynamically matches site IDs or site names across all configured RegionProfiles."""
        regions_to_search = (
            [self.registry.get(self.region_key)]
            if self.region_key
            else self.registry.list_regions()
        )
        for region in regions_to_search:
            for site in region.sites:
                if site.id.lower() in q_lower:
                    return site.id
                tokens = [t for t in re.split(r"[\s,&\-/]+", site.name.lower()) if len(t) >= 4]
                if any(tok in q_lower for tok in tokens[:2]):
                    return site.id
        # Common short aliases
        for alias, sid in (
            ("jebel ali", "SITE-JA-01"),
            ("al quoz", "SITE-AQ-01"),
            ("dubai south", "SITE-DS-01"),
            ("west valley", "SITE-US-01"),
            ("seville", "SITE-EU-01"),
            ("ennore", "SITE-TN-01"),
        ):
            if alias in q_lower:
                return sid
        return None

    def classify_intent(self, query: str) -> CopilotIntent:
        """Classifies the primary domain of the user query."""
        q = query.lower().strip()

        greeting_words = [
            "hello", "hi", "hey", "salam", "salaam", "marhaba", "welcome", "greetings",
            "good morning", "good afternoon", "good evening", "ahlan", "good day", "hola", "bonjour",
        ]
        if any(re.search(r"\b" + re.escape(w) + r"\b", q) for w in greeting_words):
            if not any(op in q for op in ["bus", "fleet", "misting", "renal", "kidney", "egfr", "resolution", "decree", "fine", "penalty", "shap", "osha"]):
                return CopilotIntent.GREETING

        joke_phrases = ["joke", "funny", "laugh", "humor", "tell me a joke", "make me laugh", "say a joke", "crack a joke", "نكتة", "مزحة"]
        if any(w in q for w in joke_phrases):
            return CopilotIntent.CONVERSATIONAL

        if re.search(r"hal+ucinat", q) or any(w in q for w in ["are you lying", "can i trust you", "is this real", "is this accurate", "are you accurate", "are you real", "are you fake"]):
            return CopilotIntent.CONVERSATIONAL

        slang_phrases = ["yo", "yo dude", "dude", "sup", "what's up", "whats up", "hey man", "hey dude", "howdy", "hiya", "peace"]
        if any(re.search(r"\b" + re.escape(w) + r"\b", q) for w in slang_phrases):
            if not any(op in q for op in ["bus", "fleet", "misting", "renal", "kidney", "egfr", "resolution", "decree", "fine", "penalty", "shap"]):
                return CopilotIntent.CONVERSATIONAL

        site_keywords = ["site", "jebel", "ali", "quoz", "south", "phoenix", "seville", "chennai", "ennore", "worker", "status", "situation", "heat", "port", "safe", "terminal"]
        if re.search(r"\b(how\s*(are\s*you|are\s*u|r\s*u|u|do\s*you\s*do|is\s*it\s*going|u\s*doing|you\s*doing))\b", q):
            if not any(k in q for k in site_keywords):
                return CopilotIntent.CONVERSATIONAL

        conv_phrases = [
            "who are you", "what are you", "what can you do", "what do you do", "what do u do",
            "what is your main work", "what is your work", "what is your job", "what is your role",
            "what is your purpose", "what are your tasks", "what are your main tasks",
            "what does this bot do", "what does the copilot do",
            "what does thermosentinel do", "what is thermosentinel",
            "tell me about thermosentinel", "how are you", "how are you doing",
            "how do you do", "how u do", "how are u", "how r u", "hows it going", "how's it going",
            "tell me about yourself", "who made you", "who created you", "thank you", "thanks",
            "appreciate it", "great job", "nice", "cool", "can you speak arabic", "can you speak english",
            "how do you work", "introduce yourself", "help", "how can you help", "how can you assist",
            "what can i ask", "what can i ask you", "capabilities", "your capabilities",
            "poem", "poetry", "write a poem", "story", "tell me a story",
        ]
        conv_ar_phrases = [
            "من أنت", "ماذا تفعل", "ما هو عملك", "ما هو عملك الرئيسي", "ما هي مهامك", "ما هي وظيفتك",
            "كيف حالك", "شكر", "شكرا", "شكراً", "يعطيك العافية", "من صنعك", "ما هي منصة ثيرموسينتينل",
            "ما هي مميزاتك", "مساعدة", "كيف تساعدني", "هل تهلوس", "هل أنت حقيقي", "قصيدة",
        ]
        if any(w in q for w in conv_ar_phrases):
            return CopilotIntent.CONVERSATIONAL

        if any(re.search(r"\b" + re.escape(w) + r"\b", q) for w in conv_phrases):
            if not any(op in q for op in ["bus", "fleet", "misting", "renal", "kidney", "egfr", "resolution", "decree", "fine", "penalty", "shap", "site", "jebel", "ali", "quoz", "status"]):
                return CopilotIntent.CONVERSATIONAL

        follow_up_phrases = [
            "tell me more", "tell me more about", "tell me more abou", "explain further",
            "give me details", "give more details", "elaborate", "can you elaborate", "what else",
            "go deeper", "more details", "what does this mean", "break it down", "expand on this",
            "more info", "what are the details", "explain in detail", "tell me about this",
            "tell me about it", "tell me about this site",
        ]
        if any(w in q for w in follow_up_phrases):
            return CopilotIntent.FOLLOW_UP_ELABORATION

        first_aid_phrases = [
            "first aid", "faint", "fainted", "unconscious", "collapse", "collapsed", "dizzy",
            "vomit", "vomiting", "seizure", "emergency triage", "treat heat stroke", "cramps",
            "998", "911", "112", "108", "ambulance", "paramedic emergency",
        ]
        if any(w in q for w in first_aid_phrases):
            return CopilotIntent.FIRST_AID

        edu_phrases = [
            "heat stroke vs", "heat exhaustion", "difference between heat stroke", "symptom", "symptoms",
            "hydration tip", "hydration guidelines", "water intake", "how much water", "drink water",
            "electrolytes", "wbgt formula", "what is wbgt", "how wbgt is calculated", "body temperature",
            "prevent heat illness", "nutrition in summer",
        ]
        if any(w in q for w in edu_phrases):
            return CopilotIntent.CLINICAL_EDUCATION

        platform_phrases = [
            "how to use", "how do i use", "what is sentinel", "hardware twin", "how to export",
            "command palette", "change region", "safe harbor shield", "what models",
            "how does thermosentinel work", "explain features", "what can this app do",
        ]
        if any(w in q for w in platform_phrases):
            return CopilotIntent.PLATFORM_GUIDANCE

        plan_phrases = [
            "plan", "make a plan", "create a plan", "operational plan", "action plan",
            "contingency plan", "plan for tomorrow", "safety plan", "intervention plan",
            "how to plan", "heat action plan", "work plan", "shift plan", "planning",
            "master plan", "emergency plan", "risk plan", "give me a plan",
        ]
        if any(re.search(r"\b" + re.escape(w) + r"\b", q) for w in plan_phrases):
            return CopilotIntent.ACTION_PLAN

        if any(w in q for w in ["law", "decree", "resolution", "resolution 44", "mohre", "osha", "gdpr", "ndma", "ilo", "legal", "fine", "penalty", "illegal", "midday", "ban"]):
            return CopilotIntent.REGULATORY_COMPLIANCE

        if any(w in q for w in ["why", "cause", "driver", "explain jebel ali", "explain risk", "attribution", "reason", "shap", "risk", "thermal", "wbgt", "temperature", "heat stress", "hazard", "threat", "anomaly"]):
            return CopilotIntent.ALERT_EXPLANATION

        if any(w in q for w in ["bus", "fleet", "misting", "water tanker", "dcas", "ems", "depot", "transport", "staging"]):
            return CopilotIntent.FLEET_LOGISTICS

        if any(w in q for w in ["renal", "kidney", "egfr", "kdigo", "dehydration rate", "urine", "biomarker"]):
            return CopilotIntent.CLINICAL_RENAL

        op_phrases = ["action", "checklist", "what should", "intervention", "protocol", "raci", "next step", "next steps", "directives", "what to do", "what must be done", "operational checklist"]
        if any(w in q for w in op_phrases) or re.search(r"\b(what\s+(should|must|can)\s+(i|we)\s+do|what\s+actions?|do\s+for\s+outdoor)\b", q):
            return CopilotIntent.OPERATIONAL_INTERVENTION

        overview_phrases = [
            "overview", "briefing", "site briefing", "surveillance overview",
            "site overview", "status briefing", "site status", "surveillance status",
            "status of site", "current status", "daily briefing", "situation report", "sitrep",
            "situation", "status", "update", "how is", "how are things", "how things look",
            "what is happening", "whats happening", "what is going on", "whats going on",
            "condition", "conditions", "tell me about", "whatsa status", "whats status",
            "what is status", "what is the status", "whats the status", "worker safety", "safe",
            "workers safe", "current state",
        ]
        if any(w in q for w in overview_phrases) or re.search(r"\b(what('?s|sa)?\s+(the\s+)?(status|situation|condition|state|sitrep))\b", q):
            return CopilotIntent.GENERAL_OVERVIEW

        if self._match_site_from_query(q) is not None:
            return CopilotIntent.GENERAL_OVERVIEW

        return CopilotIntent.CONVERSATIONAL

    def retrieve(
        self,
        query: str,
        site_id: Optional[str] = None,
        target_date: str = "2025-08-20",
    ) -> RetrievedContextPacket:
        """Performs tri-vector retrieval across live state and statutory codex."""
        intent = self.classify_intent(query)
        matched_site = self._match_site_from_query(query.lower())
        resolved_site_id = matched_site or site_id

        live_ctx = self.context_builder.build_site_context(
            site_id=resolved_site_id,
            target_date=target_date,
        )

        augmented_query = f"{query} {intent.value}"
        articles = self.codex.search_codex(
            augmented_query,
            limit=2,
            region_key=live_ctx.region_id,
        )

        if intent in (CopilotIntent.GREETING, CopilotIntent.CONVERSATIONAL):
            citations: List[str] = []
        else:
            citations = [art.citation for art in articles if art.citation]
            citations.append(f"ThermoSentinel Lakehouse Telemetry ({live_ctx.site_name}, {target_date})")

        return RetrievedContextPacket(
            intent=intent,
            user_query=query,
            target_site_id=live_ctx.site_id,
            target_site_name=live_ctx.site_name,
            live_context=live_ctx,
            statutory_articles=articles,
            citations=citations,
            retrieval_confidence=0.98,
        )
