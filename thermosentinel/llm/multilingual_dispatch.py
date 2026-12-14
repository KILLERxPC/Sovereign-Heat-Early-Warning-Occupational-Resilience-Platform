"""
ThermoSentinel International Multilingual Frontline Dispatch Engine.
Generates localized supervisory and worker messaging cards and spoken TTS
scripts across English, Spanish, French, Arabic, Urdu, Hindi, Tamil, and Malayalam.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from thermosentinel.llm.jais_runner import JaisInferenceRunner
from thermosentinel.regions.registry import get_region_profile, get_region_registry


@dataclass
class MultilingualDispatchCard:
    """Complete multi-language frontline safety dispatch package."""
    alert_id: str
    site_id: str
    site_name: str
    tier: str
    arabic_text: str
    english_text: str
    urdu_text: str
    hindi_text: str
    audio_tts_scripts: Dict[str, str]
    whatsapp_preview_markdown: str
    malayalam_text: str = ""
    spanish_text: str = ""
    french_text: str = ""
    tamil_text: str = ""
    audio_tts_phonetic: Dict[str, str] = field(default_factory=dict)
    region_id: str = "global_ilo"


def generate_multilingual_dispatch(
    alert_dict: Dict[str, Any],
    jais_runner: Optional[JaisInferenceRunner] = None,
) -> MultilingualDispatchCard:
    """
    Generates a region-aware multi-language dispatch card for mobile messaging
    and spoken foreman audio playback.
    """
    if jais_runner is None:
        jais_runner = JaisInferenceRunner()

    site_id = alert_dict.get("site_id", "")
    region_key = alert_dict.get("region_id") or alert_dict.get("region_key")
    registry = get_region_registry()
    if region_key:
        region = registry.get(region_key)
    elif site_id:
        region = registry.find_region_for_site(site_id) or get_region_profile()
    else:
        region = get_region_profile()

    resolved_site_id = site_id or region.default_site.id
    site_name = alert_dict.get("site_name") or (
        region.get_site(resolved_site_id).name if region.get_site(resolved_site_id) else region.default_site.name
    )
    tier = alert_dict.get("tier", "Warning")
    wbgt = round(float(alert_dict.get("wbgt", 33.4)), 1)
    prob_pct = round(float(alert_dict.get("calibrated_p", 0.833)) * 100.0, 1)
    statute = region.regulatory.primary_statute

    english = (
        f"THERMOSENTINEL EARLY WARNING | Tier: {tier}\n"
        f"Site: {site_name} ({resolved_site_id}) — {region.region_name}\n"
        f"Peak WBGT: {wbgt}°C | Risk Probability: {prob_pct}%\n"
        f"Mandatory Action ({statute}): Deploy 15-minute shaded rest per hour and chilled electrolyte hydration stations."
    )

    spanish = (
        f"THERMOSENTINEL ALERTA TEMPRANA | Nivel: {tier}\n"
        f"Sitio: {site_name} ({resolved_site_id})\n"
        f"WBGT Máximo: {wbgt}°C | Probabilidad de Riesgo: {prob_pct}%\n"
        f"Acción Obligatoria: Aplicar pausas de 15 minutos a la sombra por hora y estaciones de hidratación fría con electrolitos."
    )

    french = (
        f"THERMOSENTINEL ALERTE PRÉCOCE | Niveau: {tier}\n"
        f"Site: {site_name} ({resolved_site_id})\n"
        f"WBGT Maximal: {wbgt}°C | Probabilité de Risque: {prob_pct}%\n"
        f"Action Obligatoire: Instaurer 15 minutes de repos à l'ombre par heure et des stations d'hydratation fraîche."
    )

    arabic = (
        f"منصة ثيرموسينتينل للإنذار المبكر | تنبيه وقائي ({tier})\n"
        f"الموقع: {site_name}\n"
        f"درجة الحرارة الرطبة المقاسة: {wbgt} درجة مئوية (احتمالية الخطر: {prob_pct}٪)\n"
        f"الإجراء المطلوب: تطبيق فترات راحة مظللة لمدة 15 دقيقة كل ساعة وتوفير محطات ماء مبرد مع أملاح تعويضية فوراً."
    )

    urdu = (
        f"تھرمو سینٹینیل پیشگی وارننگ الرٹ ({tier})\n"
        f"مقام: {site_name}\n"
        f"گرمی اور حبس کی شدت (WBGT): {wbgt}°C (خطرہ: {prob_pct}٪)\n"
        f"ضروری ہدایات: حفاظتی ضابطوں کے مطابق تمام ورکرز کو ہر گھنٹے بعد ۱۵ منٹ سائے میں آرام اور او آر ایس ملا ٹھنڈا پانی فراہم کریں۔"
    )

    hindi = (
        f"थर्मोसेंटिनल अर्ली वार्निंग अलर्ट ({tier})\n"
        f"स्थान: {site_name}\n"
        f"वेट-बल्ब तापमान (WBGT): {wbgt}°C (जोखिम: {prob_pct}%)\n"
        f"अनिवार्य निर्देश: सुरक्षा मानकों के अनुसार हर घंटे 15 मिनट छाया में विश्राम दें और ठंडा ओआरएस युक्त पानी तुरंत उपलब्ध कराएं।"
    )

    tamil = (
        f"தெர்மோசென்டினல் முன்னெச்சரிக்கை ({tier})\n"
        f"இடம்: {site_name}\n"
        f"வெப்ப குறியீடு (WBGT): {wbgt}°C (ஆபத்து: {prob_pct}%)\n"
        f"கட்டாய நடவடிக்கை: மணிநேரத்திற்கு 15 நிமிடம் நிழல் ஓய்வு மற்றும் குளிர்ந்த ORS குடிநீர் வழங்கவும்."
    )

    malayalam = (
        f"തെർമോസെന്റിനൽ മുൻകരുതൽ മുന്നറിയിപ്പ് ({tier})\n"
        f"സ്ഥലം: {site_name}\n"
        f"താപ സൂചിക (WBGT): {wbgt}°C (അപകട സാധ്യത: {prob_pct}%)\n"
        f"നിർദ്ദേശം: സുരക്ഷാ മാനദണ്ഡങ്ങൾ അനുസരിച്ച് തൊഴിലാളികൾക്ക് തണലിൽ വിശ്രമവും ഒ.ആർ.എസ് അടങ്ങിയ തണുത്ത വെള്ളവും ഉടൻ നൽകുക."
    )

    audio_scripts = {
        "en": f"ThermoSentinel safety warning for {site_name}. Please enforce 15-minute shaded rest and hydration stations immediately.",
        "es": f"Alerta preventiva de ThermoSentinel para {site_name}. Aplique descansos a la sombra e hidratación inmediatamente.",
        "fr": f"Alerte préventive ThermoSentinel pour {site_name}. Veuillez activer les pauses à l'ombre et l'hydratation immédiatement.",
        "ar": f"تنبيه وقائي من منصة ثيرموسينتينل لموقع {site_name}. يرجى تطبيق فترات الراحة المظللة والترطيب فوراً.",
        "ur": f"تھرمو سینٹینیل وارننگ برائے {site_name}۔ برائے مہربانی ورکرز کو سائے میں آرام اور او آر ایس ملا پانی دیں۔",
        "hi": f"थर्मोसेंटिनल सुरक्षा अलर्ट: {site_name} में तुरंत छायादार आराम और ओआरएस पानी उपलब्ध कराएं।",
        "ta": f"தெர்மோசென்டினல் பாதுகாப்பு எச்சரிக்கை: {site_name} தளத்தில் நிழல் ஓய்வு மற்றும் குடிநீர் வழங்கவும்.",
        "ml": f"തെർമോസെന്റിനൽ സുരക്ഷാ മുന്നറിയിപ്പ്: {site_name} ൽ തൊഴിലാളികൾക്ക് തണലിൽ വിശ്രമവും വെള്ളവും നൽകുക.",
    }

    audio_phonetic = {
        "en": audio_scripts["en"],
        "es": audio_scripts["es"],
        "fr": audio_scripts["fr"],
        "ar": f"Tanbeeh wiqaa'ee min ThermoSentinel fee {site_name}. Yurjaa tatbeeq fataraat ar-raahah al-muzallalah wal-tarteeb fowran.",
        "ur": f"ThermoSentinel Alert baraye {site_name}. Baraye mehrbani workers ko saaye mein aaram aur thanda paani dein.",
        "hi": f"ThermoSentinel suraksha alert {site_name}. Kripya shramikon ko turant chhayadaar aaram aur ORS paani uplabdh karayein.",
        "ta": f"ThermoSentinel pathukappu echarikkai {site_name}. Udane nizhal oyvu matrum ORS thanneer vazhangavum.",
        "ml": f"ThermoSentinel suraksha munnariyippu {site_name}. Thozhilalikalikku thanalil vishramavum thadutha vellavum nalkuka.",
    }

    wa_preview = (
        f"```\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"  THERMOSENTINEL DISPATCH | {tier.upper()} ALERT  \n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{english}\n\n"
        f"────────────────────────────────────────\n"
        f"{spanish}\n\n"
        f"────────────────────────────────────────\n"
        f"{arabic}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"[ 1-CLICK ACTIONS ]\n"
        f"[ACKNOWLEDGE & START 15M BREAK]  [CONFIRM HYDRATION]\n"
        f"```"
    )

    return MultilingualDispatchCard(
        alert_id=alert_dict.get("alert_id", "ALT-001"),
        site_id=resolved_site_id,
        site_name=site_name,
        tier=tier,
        arabic_text=arabic,
        english_text=english,
        urdu_text=urdu,
        hindi_text=hindi,
        audio_tts_scripts=audio_scripts,
        whatsapp_preview_markdown=wa_preview,
        malayalam_text=malayalam,
        spanish_text=spanish,
        french_text=french,
        tamil_text=tamil,
        audio_tts_phonetic=audio_phonetic,
        region_id=region.region_id,
    )
