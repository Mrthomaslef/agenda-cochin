import json
import os
import re

gardes_path = "/Users/thomaslefevre/Documents/Agendainterventionnel/cochin_gardes.json"
with open(gardes_path) as f:
    gardes_dict = json.load(f)

planning_path = "/Users/thomaslefevre/Documents/Agendainterventionnel/cochin_planning.json"
with open(planning_path) as f:
    general_planning = json.load(f)

# Congés de Thomas + fermetures de postes (prioritaires sur toute vacation habituelle)
_conges_path = "/Users/thomaslefevre/Documents/Agendainterventionnel/conges_thomas.json"
try:
    with open(_conges_path) as f:
        conges_data = json.load(f)
except FileNotFoundError:
    conges_data = {"conges": [], "fermetures": []}

# Vacations de Thomas extraites automatiquement du dernier planning d'Anne-Marie (sync_planning.py)
_my_auto_path = "/Users/thomaslefevre/Documents/Agendainterventionnel/my_planning_auto.json"
try:
    with open(_my_auto_path) as f:
        my_planning_auto = json.load(f)
except FileNotFoundError:
    my_planning_auto = {}

# Internes par poste (lecture seule du planning des internes, jamais modifié ici)
_internes_path = "/Users/thomaslefevre/Documents/planning-interne/internes_data.json"
internes_by_day = {}
try:
    with open(_internes_path) as f:
        _int_sched = json.load(f).get("schedule", {})
    for _iso, _day in _int_sched.items():
        _out = {}
        for _per in ("am", "pm"):
            _out[_per] = [[_e.get("poste", ""), _e.get("interne", "")] for _e in (_day.get(_per) or []) if _e.get("interne")]
        internes_by_day[_iso] = _out
except Exception as _int_err:
    print("Warning: internes_data.json non lu:", _int_err)

def _clean_annuaire_entry(item):
    out = {}
    for k, v in item.items():
        if k == "email":
            if isinstance(v, str) and v.strip():
                out["email"] = v.strip().replace("@", "[at]")
            continue
        if isinstance(v, str):
            v = re.sub(r"\s*\([A-Za-z0-9._%+-]+@[A-Za-z0-9-]+[.][A-Za-z.]{2,}\)", "", v)
            v = re.sub(r"\s*•\s*[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+[.][A-Za-z.]{2,}", "", v)
            v = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+[.][A-Za-z.]{2,}\s*(?:•\s*)?", "", v)
            v = re.sub(r"\(\s*:\s*\)", "", v).strip()
        out[k] = v
    return out


try:
    from sync_annuaire import sync_annuaire
    sync_annuaire(fetch_cloud=False)
except Exception as _ann_err:
    print("Warning: sync_annuaire skipped:", _ann_err)

with open("/Users/thomaslefevre/Documents/Agendainterventionnel/cochin_annuaire.json") as f:
    cochin_phone_directory = [_clean_annuaire_entry(item) for item in json.load(f)]


def js_json(obj):
    """JSON sûr à insérer dans un <script> (empêche toute sortie via </script>)."""
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def assert_no_sensitive_data(html):
    """La page est PUBLIQUE (GitHub Pages) : refuser de générer si des données identifiantes s'y trouvent."""
    checks = {
        "IPP": r"IPP[^0-9<]{0,15}[0-9]{7,10}",
        "date de naissance": r"n[ée]e? le [0-9]{2}/[0-9]{2}/[0-9]{4}",
        "adresse e-mail": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+[.][A-Za-z.]{2,}",
        "téléphone": r"0[67](?:[ .]?[0-9]{2}){4}",
        "code PIN en clair": r"cleanPin !== ",
        "eval_code": r"eval_code",
    }
    problems = []
    for label, pattern in checks.items():
        m = re.search(pattern, html)
        if m:
            problems.append(f"{label}: {m.group(0)[:40]!r}")
    if problems:
        raise SystemExit(
            "REFUS DE GÉNÉRER index.html : données sensibles détectées dans la page publique -> "
            + " ; ".join(problems)
            + "\nLes données patients / perso doivent passer par l'API sécurisée (voir SECURITE.md)."
        )


html_template = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <meta name="apple-mobile-web-app-title" content="Cochin RI" />
  <meta name="application-name" content="Cochin RI" />
  <meta name="theme-color" content="#F8FAFC" />
  <link rel="manifest" href="manifest.json?v=3" />
  <link rel="icon" type="image/svg+xml" href="icon.svg?v=3" />
  <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png?v=3" />
  <link rel="icon" type="image/png" sizes="192x192" href="icon-192.png?v=3" />
  <link rel="icon" type="image/png" sizes="512x512" href="icon-512.png?v=3" />
  <link rel="icon" type="image/png" sizes="64x64" href="favicon.png?v=3" />
  <title>Cochin RI — Dr T. Lefèvre</title>
  <style>
    :root {
      --bg: #F8FAFC;
      --bg-card: #FFFFFF;
      --bg-elevated: #F1F5F9;
      --border: #E2E8F0;
      --text: #0F172A;
      --text-muted: #64748B;
      --primary: #0284C7;
      --primary-dark: #0369A1;
      --acte: #E11D48;       /* Corail vif */
      --biopsie: #7C3AED;    /* Violet Améthyste */
      --cs: #2563EB;         /* Bleu Azur */
      --img: #0D9488;        /* Turquoise */
      --mail-rdv: #D97706;   /* Ambre Doré */
      --perso-msg: #DB2777;  /* Rose Magenta */
      --garde: #DC2626;      /* Rouge Garde */
      --success: #16A34A;
      --warning: #D97706;
      --danger: #DC2626;
      --safe-top: env(safe-area-inset-top, 0px);
      --safe-bottom: env(safe-area-inset-bottom, 0px);
    }

    * {
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
      -webkit-touch-callout: none;
    }

    html, body {
      margin: 0;
      padding: 0;
      width: 100%;
      -webkit-user-select: none;
      user-select: none;
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      overflow-y: auto;
      overflow-x: hidden;
      padding-bottom: calc(146px + var(--safe-bottom));
    }

    /* Autoriser la sélection de texte dans les fiches patients et champs de recherche */
    input, textarea, .detail-value, .event-ipp {
      -webkit-user-select: text;
      user-select: text;
    }

    /* LOCK SCREEN */
    #lock-screen {
      position: fixed;
      inset: 0;
      z-index: 9999;
      background: radial-gradient(circle at 50% 20%, #E0F2FE 0%, #F8FAFC 70%);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }
    #lock-screen.hidden { display: none; }
    .lock-card {
      width: 100%;
      max-width: 340px;
      text-align: center;
      background: #FFFFFF;
      border: 1px solid #E2E8F0;
      border-radius: 22px;
      padding: 28px 22px;
      box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
    }
    .lock-logo {
      width: 68px;
      height: 68px;
      border-radius: 18px;
      overflow: hidden;
      margin: 0 auto 14px;
      border: 1px solid rgba(2, 132, 199, 0.35);
      box-shadow: 0 8px 20px rgba(2, 132, 199, 0.2);
      background: #FFFFFF;
    }
    .lock-logo img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }
    .lock-title {
      font-size: 20px;
      font-weight: 800;
      color: #0F172A;
      margin: 0 0 4px;
    }
    .lock-sub {
      font-size: 13px;
      color: var(--text-muted);
      margin: 0 0 22px;
    }
    .pin-form {
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-width: 240px;
      margin: 0 auto;
    }
    .pin-kbd-input {
      width: 100%;
      height: 52px;
      border-radius: 14px;
      border: 1.5px solid var(--primary);
      background: #F8FAFC;
      color: #0F172A;
      font-size: 24px;
      font-weight: 700;
      letter-spacing: 8px;
      text-align: center;
      outline: none;
      padding: 0 12px;
      box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.12);
    }
    .pin-kbd-input::placeholder {
      font-size: 14px;
      letter-spacing: normal;
      font-weight: 500;
      color: var(--text-muted);
    }
    .pin-kbd-input:focus {
      box-shadow: 0 0 0 4px rgba(2, 132, 199, 0.25);
    }
    .pin-submit-btn {
      height: 46px;
      border-radius: 12px;
      border: 1px solid var(--primary-dark);
      background: var(--primary);
      color: #fff;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
    }
    .pin-submit-btn:active {
      transform: scale(0.97);
    }
    .lock-error {
      color: var(--danger);
      font-size: 13px;
      margin-top: 14px;
      min-height: 20px;
    }

    /* COMPACT HEADER (OPTIMISÉ DYNAMIC ISLAND / MODE APP STANDALONE - THÈME CLAIR) */
    .app-header {
      position: sticky;
      top: 0;
      z-index: 100;
      background: rgba(255, 255, 255, 0.94);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-bottom: 1px solid var(--border);
      box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
      padding: max(10px, calc(var(--safe-top) + 6px)) 14px 8px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      width: 100%;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 9px;
      min-width: 0;
    }
    .brand-badge {
      width: 32px;
      height: 32px;
      border-radius: 9px;
      overflow: hidden;
      border: 1px solid rgba(2, 132, 199, 0.35);
      box-shadow: 0 2px 6px rgba(2, 132, 199, 0.15);
      flex-shrink: 0;
      background: #FFFFFF;
    }
    .brand-badge img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }
    .brand-text h1 {
      font-size: 14px;
      font-weight: 800;
      color: #0F172A;
      margin: 0;
      letter-spacing: -0.2px;
    }
    .brand-text p {
      font-size: 10px;
      color: var(--text-muted);
      margin: 0;
    }
    .header-actions {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }
    .btn-icon {
      border: 1px solid var(--border);
      background: #F8FAFC;
      color: #0F172A;
      border-radius: 8px;
      padding: 5px 9px;
      font-size: 11.5px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
    }
    .sync-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--success);
    }
    .sync-dot.loading {
      background: var(--warning);
      animation: pulse 1s infinite;
    }
    @keyframes pulse {
      0%, 100% { opacity: 1; }
      50% { opacity: 0.3; }
    }

    /* KPI BAR (DOCKED AT BOTTOM ABOVE MAIN NAV - THÈME CLAIR) */
    .kpi-strip {
      pointer-events: auto;
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 4px;
      width: 100%;
      max-width: 500px;
      background: rgba(255, 255, 255, 0.96);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid #CBD5E1;
      border-radius: 14px;
      padding: 4px;
      box-shadow: 0 6px 20px rgba(15, 23, 42, 0.10);
    }
    .kpi-box {
      background: #F8FAFC;
      border: 1px solid #E2E8F0;
      border-radius: 10px;
      padding: 4px 2px;
      text-align: center;
      cursor: pointer;
      min-width: 0;
      transition: all 0.15s ease;
    }
    .kpi-box.active {
      background: #E0F2FE;
      border-color: var(--primary);
      box-shadow: 0 0 0 1px rgba(2, 132, 199, 0.30);
    }
    .kpi-val {
      font-size: 13px;
      font-weight: 800;
      color: #0F172A;
      line-height: 1.1;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .kpi-lbl {
      font-size: 9px;
      color: var(--text-muted);
      margin-top: 1px;
      font-weight: 700;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .kpi-box.active .kpi-lbl {
      color: #0369A1;
    }

    .main-content {
      padding: 8px 12px 24px;
      max-width: 680px;
      width: 100%;
      margin: 0 auto;
    }
    @media (min-width: 768px) {
      .main-content {
        max-width: 1180px;
        padding: 12px 20px 32px;
      }
    }

    /* CONTROLS STACK (NO HORIZONTAL OVERFLOW ON ANY MOBILE SCREEN) */
    .agenda-controls {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-bottom: 8px;
      width: 100%;
    }
    @media (min-width: 640px) {
      .agenda-controls {
        flex-direction: row;
      }
      .agenda-controls > .segmented {
        flex: 1;
      }
    }
    .segmented {
      display: flex;
      width: 100%;
      background: #F1F5F9;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 2px;
      gap: 2px;
    }
    .seg-btn {
      flex: 1;
      min-width: 0;
      border: none;
      background: transparent;
      color: var(--text-muted);
      font-size: 12px;
      font-weight: 700;
      padding: 6px 4px;
      border-radius: 8px;
      cursor: pointer;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      transition: all 0.15s ease;
    }
    .seg-btn.active {
      background: #FFFFFF;
      color: #0F172A;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.10);
    }
    .seg-btn.scope-active {
      background: linear-gradient(135deg, #0284C7, #4F46E5);
      color: #fff;
    }

    /* DATE NAV */
    .date-nav {
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 6px 8px;
      margin-bottom: 8px;
      gap: 8px;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .date-nav-center {
      text-align: center;
      cursor: pointer;
      min-width: 0;
      flex: 1;
    }
    .date-nav-title {
      font-size: 13.5px;
      font-weight: 800;
      color: #0F172A;
      text-transform: capitalize;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .date-nav-sub {
      font-size: 10.5px;
      color: #B45309;
      font-weight: 600;
      margin-top: 1px;
      display: none;
    }
    .nav-arrow {
      width: 30px;
      height: 30px;
      flex-shrink: 0;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg-elevated);
      color: var(--text);
      font-size: 16px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }

    /* COMPACT GARDES STRIP */
    .garde-strip {
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
      padding: 2px 0 8px;
      width: 100%;
    }
    .garde-strip::-webkit-scrollbar { display: none; }
    .garde-strip-lbl {
      font-size: 10px;
      font-weight: 800;
      color: #B91C1C;
      white-space: nowrap;
      padding: 4px 8px;
      border-radius: 7px;
      background: #FEF2F2;
      border: 1px solid #FECACA;
      text-decoration: none;
      flex-shrink: 0;
    }
    .garde-chip {
      border: 1px solid #FECACA;
      background: #FFFFFF;
      color: #B91C1C;
      padding: 4px 8px;
      border-radius: 7px;
      font-size: 10.5px;
      font-weight: 700;
      white-space: nowrap;
      cursor: pointer;
      flex-shrink: 0;
    }
    .garde-chip.active {
      background: #DC2626;
      color: #fff;
      border-color: #B91C1C;
    }

    /* VACATION CARDS & COLORED POST PILLS (LIGHT THEME) */
    .vac-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 7px;
      margin-bottom: 10px;
    }
    .vac-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 8px 10px;
      min-width: 0;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .vac-period {
      font-size: 9.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.6px;
      color: var(--text-muted);
      margin-bottom: 5px;
    }
    .post-pills {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }
    .post-pill-interne {
      font-size: 9.5px;
      font-weight: 600;
      opacity: 0.8;
      margin-left: 2px;
      white-space: nowrap;
    }
    .post-pill {
      display: inline-flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px;
      padding: 3px 7px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 700;
      line-height: 1.25;
      max-width: 100%;
      overflow-wrap: break-word;
    }
    /* High-contrast light palette for hospital & private posts */
    .post-tdm-achard { background: #ECFEFF; color: #0E7490; border: 1px solid #A5F3FC; }
    .post-gestes     { background: #FFF7ED; color: #C2410C; border: 1px solid #FED7AA; }
    .post-cs         { background: #EEF2FF; color: #4338CA; border: 1px solid #C7D2FE; }
    .post-echo       { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
    .post-irm        { background: #FAF5FF; color: #6D28D9; border: 1px solid #E9D5FF; }
    .post-sau        { background: #F0F9FF; color: #0369A1; border: 1px solid #BAE6FD; }
    .post-staff      { background: #FEFCE8; color: #A16207; border: 1px solid #FEF08A; }
    .post-liberal    { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
    .post-libre      { background: #F1F5F9; color: #475569; border: 1px dashed #CBD5E1; }
    .post-closed     { background: #FEF2F2; color: #B91C1C; border: 1px dashed #FCA5A5; }

    /* GARDE BANNER */
    .garde-banner {
      border-radius: 10px;
      padding: 7px 11px;
      margin-bottom: 8px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      background: #F8FAFC;
      border: 1px solid var(--border);
      color: #0F172A;
    }
    .garde-banner.is-me {
      background: linear-gradient(135deg, #FEF2F2, #FFF7ED);
      border: 1.5px solid #EF4444;
      color: #991B1B;
      font-weight: 800;
    }
    .garde-banner.is-marie {
      background: linear-gradient(135deg, #FDF2F8, #FFF1F2);
      border: 1px solid #F472B6;
      padding: 4px 9px;
      font-size: 11px;
      color: #9D174D;
      font-weight: 700;
    }
    .garde-strip-lbl-marie {
      font-size: 9.5px;
      font-weight: 700;
      color: #9D174D;
      white-space: nowrap;
      padding: 3px 7px;
      border-radius: 7px;
      background: #FDF2F8;
      border: 1px solid #F472B6;
      flex-shrink: 0;
    }
    .garde-chip-marie {
      border: 1px solid #F472B6;
      background: #FFFFFF;
      color: #9D174D;
      padding: 3px 7px;
      border-radius: 7px;
      font-size: 9.5px;
      font-weight: 700;
      white-space: nowrap;
      cursor: pointer;
      flex-shrink: 0;
    }
    .garde-chip-marie.active {
      background: #DB2777;
      color: #fff;
      border-color: #BE185D;
    }
    .post-marie {
      background: #FDF2F8;
      color: #9D174D;
      border: 1px solid #F472B6;
      font-weight: 700;
    }
    .ws-day.is-marie-garde {
      border: 1px solid #DB2777 !important;
      background: #FDF2F8 !important;
    }
    .month-cell.is-marie-garde {
      border: 1px solid #DB2777 !important;
      background: #FDF2F8 !important;
    }

    /* EVENT CARDS — CLEAN & STREAMLINED (LIGHT THEME) */
    .section-label {
      font-size: 10.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.6px;
      color: var(--text-muted);
      margin: 8px 2px 6px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .event-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--primary);
      border-radius: 11px;
      padding: 9px 11px;
      margin-bottom: 7px;
      cursor: pointer;
      width: 100%;
      overflow-wrap: break-word;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .event-card.type-acte     { border-left-color: var(--acte); background: linear-gradient(90deg, rgba(225,29,72,0.04) 0%, #FFFFFF 35%); }
    .event-card.type-biopsie  { border-left-color: var(--biopsie); background: linear-gradient(90deg, rgba(124,58,237,0.04) 0%, #FFFFFF 35%); }
    .event-card.type-cs       { border-left-color: var(--cs); background: linear-gradient(90deg, rgba(37,99,235,0.04) 0%, #FFFFFF 35%); }
    .event-card.type-img      { border-left-color: var(--img); background: linear-gradient(90deg, rgba(13,148,136,0.04) 0%, #FFFFFF 35%); }
    .event-card.type-img-compact {
      border-left: 3px solid var(--img);
      padding: 5px 9px;
      margin-bottom: 5px;
      border-radius: 9px;
      background: linear-gradient(90deg, rgba(13,148,136,0.05) 0%, #FFFFFF 45%);
    }
    .event-card.type-mail-rdv { border-left-color: var(--mail-rdv); background: linear-gradient(90deg, rgba(217,119,6,0.06) 0%, #FFFFFF 45%); }
    .event-card.type-marie-garde {
      border: 1px solid #F472B6;
      border-left: 3.5px solid #DB2777;
      padding: 6px 9px;
      background: linear-gradient(90deg, #FDF2F8 0%, #FFFFFF 100%);
    }

    .event-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      margin-bottom: 3px;
    }
    .event-top > * { min-width: 0; }
    .pill-status { flex-shrink: 0; max-width: 45%; overflow: hidden; text-overflow: ellipsis; }
    .event-time-badge {
      white-space: nowrap;
      font-size: 11px;
      font-weight: 800;
      color: #0F172A;
      background: #F1F5F9;
      border: 1px solid #E2E8F0;
      padding: 2px 7px;
      border-radius: 5px;
    }
    .pill {
      font-size: 9.5px;
      font-weight: 800;
      padding: 2px 7px;
      border-radius: 999px;
      text-transform: uppercase;
      letter-spacing: 0.3px;
      white-space: nowrap;
    }
    .pill-acte     { background: #FFE4E6; color: #BE123C; border: 1px solid #FECDD3; }
    .pill-biopsie  { background: #F3E8FF; color: #6D28D9; border: 1px solid #E9D5FF; }
    .pill-cs       { background: #DBEAFE; color: #1D4ED8; border: 1px solid #BFDBFE; }
    .pill-img      { background: #CCFBF1; color: #0F766E; border: 1px solid #99F6E4; }
    .pill-mail-rdv { background: #FEF3C7; color: #B45309; border: 1px solid #FDE68A; }
    .pill-marie    { background: #DB2777; color: #FFF; border: 1px solid #BE185D; font-weight: 800; }
    .pill-live     { background: #E0F2FE; color: #0369A1; border: 1px solid #BAE6FD; }
    .pill-aphp     { background: #F3E8FF; color: #6D28D9; border: 1px solid #E9D5FF; }
    .pill-whatsapp { background: #DCFCE7; color: #15803D; border: 1px solid #BBF7D0; }
    .pill-imessage { background: #DBEAFE; color: #1D4ED8; border: 1px solid #BFDBFE; }
    .pill-success  { background: #DCFCE7; color: #15803D; border: 1px solid #BBF7D0; }
    .pill-danger   { background: #FEE2E2; color: #B91C1C; border: 1px solid #FECACA; }
    .pill-warn     { background: #FEF3C7; color: #B45309; border: 1px solid #FDE68A; }

    .event-patient {
      font-size: 14px;
      font-weight: 800;
      color: #0F172A;
      margin: 2px 0;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
    }
    .event-ipp {
      font-size: 10.5px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      color: #0369A1;
      background: #E0F2FE;
      border: 1px solid #BAE6FD;
      padding: 1px 6px;
      border-radius: 5px;
      flex-shrink: 0;
    }
    .event-title {
      font-size: 12px;
      color: #334155;
      font-weight: 600;
    }
    .event-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      margin-top: 5px;
      font-size: 11px;
      color: var(--text-muted);
    }
    .doc-tag {
      display: inline-flex;
      align-items: center;
      padding: 1px 6px;
      border-radius: 5px;
      font-weight: 700;
      font-size: 10.5px;
      background: #F1F5F9;
      color: #334155;
      border: 1px solid #E2E8F0;
    }
    .doc-tag.is-tl {
      background: #E0F2FE;
      color: #0369A1;
      border: 1px solid #7DD3FC;
    }
    .alert-anticoag {
      margin-top: 6px;
      padding: 4px 8px;
      border-radius: 6px;
      background: #FEF2F2;
      border: 1px solid #FECACA;
      color: #B91C1C;
      font-size: 10.5px;
      font-weight: 700;
    }
    .anticoag-fold { border-color:#FCA5A5 !important; background:#FFFBFB !important; padding:0 !important; overflow:hidden; }
    .anticoag-fold > summary { list-style:none; cursor:pointer; display:flex; align-items:center; justify-content:space-between; gap:8px; padding:10px 12px; font-size:13px; font-weight:800; color:#B91C1C; touch-action:manipulation; }
    .anticoag-fold > summary::-webkit-details-marker { display:none; }
    .anticoag-fold > summary .af-chev { transition:transform .15s; font-size:12px; }
    .anticoag-fold[open] > summary .af-chev { transform:rotate(90deg); }
    .anticoag-fold .af-body { padding:0 12px 12px; }
    .anticoag-fold .af-tools { display:flex; align-items:center; gap:6px; margin-bottom:8px; }
    .anticoag-preview { font-size:14px; line-height:1.55; color:var(--text); background:var(--bg-elevated); padding:10px 12px; border-radius:9px; border-left:3px solid #DC2626; }
    .anticoag-preview .ap-title { font-weight:800; margin-bottom:6px; }
    .anticoag-preview .ap-line { margin-top:5px; }
    .anticoag-preview .ap-line b { color:#B91C1C; }
    html[data-theme="dark"] .anticoag-fold { background:rgba(220,38,38,0.08) !important; border-color:rgba(239,68,68,0.4) !important; }
    html[data-theme="dark"] .anticoag-fold > summary, html[data-theme="dark"] .anticoag-preview .ap-line b { color:#FCA5A5; }

    /* WEEK VIEW */
    .week-day-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 9px 10px;
      margin-bottom: 8px;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .week-day-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 6px;
      cursor: pointer;
    }
    .week-day-name {
      font-size: 13px;
      font-weight: 800;
      color: #0F172A;
      text-transform: capitalize;
    }

    /* MONTH VIEW */
    .month-grid-header {
      display: grid;
      grid-template-columns: repeat(7, minmax(0, 1fr));
      text-align: center;
      font-size: 10px;
      font-weight: 800;
      color: var(--text-muted);
      margin-bottom: 4px;
    }
    .month-grid {
      display: grid;
      grid-template-columns: repeat(7, minmax(0, 1fr));
      gap: 4px;
    }
    .month-cell {
      min-height: 60px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 3px;
      display: flex;
      flex-direction: column;
      align-items: center;
      cursor: pointer;
      min-width: 0;
    }
    .month-cell.other-month { opacity: 0.42; background: #F8FAFC; }
    .month-cell.selected {
      border-color: var(--primary);
      box-shadow: 0 0 0 1.5px var(--primary);
      background: #F0F9FF;
    }
    .month-cell.is-tl-garde {
      border-color: #EF4444 !important;
      background: #FEF2F2 !important;
    }
    .month-cell-top {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .month-day-num {
      font-size: 11px;
      font-weight: 800;
      color: #0F172A;
    }
    .month-desk-cnt {
      display: none;
    }
    .month-desk-vacs {
      display: none;
    }
    .month-desk-evs {
      display: none;
    }
    .month-vac-tag {
      font-size: 7.5px;
      font-weight: 700;
      border-radius: 4px;
      padding: 1px 2px;
      margin-top: 2px;
      text-align: center;
      width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .month-dots {
      display: flex;
      gap: 2px;
      flex-wrap: wrap;
      justify-content: center;
      margin-top: auto;
      padding-top: 2px;
    }
    .m-dot {
      width: 4.5px;
      height: 4.5px;
      border-radius: 50%;
    }
    .m-dot.acte     { background: var(--acte); }
    .m-dot.biopsie  { background: var(--biopsie); }
    .m-dot.cs          { background: var(--cs); }
    .m-dot.img         { background: var(--img); }
    .m-dot.mail-rdv    { background: var(--mail-rdv); }
    .m-dot.marie-garde { background: #DB2777; }

    @media (min-width: 768px) {
      .month-grid {
        gap: 6px;
      }
      .month-cell {
        min-height: 122px;
        padding: 6px 7px;
        border-radius: 10px;
        align-items: stretch;
        justify-content: flex-start;
        gap: 4px;
      }
      .month-cell:hover {
        border-color: #7DD3FC;
        background: #F8FAFC;
      }
      .month-cell-top {
        justify-content: space-between;
      }
      .month-day-num {
        font-size: 13px;
        font-weight: 800;
      }
      .month-vac-tag,
      .month-dots {
        display: none !important;
      }
      .month-desk-cnt {
        display: inline-block;
        font-size: 9.5px;
        font-weight: 700;
        padding: 1px 5px;
        border-radius: 999px;
        background: #E0F2FE;
        color: #0369A1;
      }
      .month-desk-vacs {
        display: flex;
        flex-direction: column;
        gap: 2px;
        padding-bottom: 3px;
        border-bottom: 1px solid #E2E8F0;
      }
      .month-desk-vac-line {
        font-size: 9.5px;
        font-weight: 600;
        line-height: 1.2;
        padding: 2px 5px;
        border-radius: 4px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .month-desk-evs {
        display: flex;
        flex-direction: column;
        gap: 2.5px;
        margin-top: 1px;
      }
      .month-desk-ev {
        font-size: 9.5px;
        line-height: 1.2;
        padding: 2px 5px;
        border-radius: 4px;
        background: #F8FAFC;
        border-left: 2.5px solid var(--primary);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        color: #0F172A;
      }
      .month-desk-ev.type-acte        { border-left-color: var(--acte); background: #FFF1F2; }
      .month-desk-ev.type-biopsie     { border-left-color: var(--biopsie); background: #FAF5FF; }
      .month-desk-ev.type-cs          { border-left-color: var(--cs); background: #EFF6FF; }
      .month-desk-ev.type-img         { border-left-color: var(--img); background: #F0FDFA; }
      .month-desk-ev.type-mail-rdv    { border-left-color: var(--mail-rdv); background: #FFFBEB; }
      .month-desk-ev.type-marie-garde { border-left-color: #DB2777; background: #FDF2F8; color: #9D174D; font-weight: 700; }
      .month-desk-more {
        font-size: 9px;
        font-weight: 700;
        color: var(--primary);
        text-align: right;
        padding-right: 2px;
      }
    }

    /* SEARCH & CHIPS */
    .search-box {
      position: relative;
      margin-bottom: 8px;
    }
    .search-input {
      width: 100%;
      height: 38px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--bg-card);
      color: var(--text);
      padding: 0 12px 0 32px;
      font-size: 13px;
      outline: none;
    }
    .search-icon {
      position: absolute;
      left: 11px;
      top: 50%;
      transform: translateY(-50%);
      font-size: 13px;
      color: var(--text-muted);
    }
    .chips-row {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      padding-bottom: 4px;
      margin-bottom: 8px;
      scrollbar-width: none;
      width: 100%;
    }
    .chips-row::-webkit-scrollbar { display: none; }
    .chip {
      border: 1px solid var(--border);
      background: var(--bg-card);
      color: #475569;
      padding: 5px 10px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      white-space: nowrap;
      cursor: pointer;
      flex-shrink: 0;
    }
    .chip.active {
      background: var(--primary);
      color: #fff;
      border-color: var(--primary-dark);
    }

    /* SCROLLABLE DAYS BAR (BARRE DES JOURS DÉFILABLE) */
    .day-strip-scroll {
      position: relative;
      display: flex;
      gap: 4px;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      padding: 2px 0 8px;
      margin-bottom: 4px;
      scrollbar-width: none;
      width: 100%;
    }
    .day-strip-scroll::-webkit-scrollbar { display: none; }
    .ws-day {
      flex: 0 0 calc((100% - 24px) * 0.156);
      min-width: 48px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 6px 3px;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;
      cursor: pointer;
    }
    .ws-day.is-weekend {
      flex: 0 0 calc((100% - 24px) * 0.11);
      min-width: 36px;
      padding: 4px 2px;
      opacity: 0.94;
      background: #F8FAFC;
      border: 1px dashed #CBD5E1;
      justify-content: center;
    }
    .ws-day.is-weekend .ws-dow {
      font-size: 7.5px;
      color: var(--text-muted);
    }
    .ws-day.is-weekend .ws-num {
      font-size: 10.5px;
      color: #475569;
    }
    .ws-day.is-weekend .ws-mon {
      display: none;
    }
    .ws-day.is-weekend .ws-vac {
      font-size: 7px;
      padding: 1px 2px;
      max-width: 100%;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .ws-day.is-weekend .ws-cnt {
      font-size: 6.5px;
      color: #64748B;
      font-weight: 700;
      line-height: 1;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .v3-week-5col-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 4px;
      margin-bottom: 6px;
    }
    .v3-week-5col-cell {
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 5px 4px;
      display: flex;
      flex-direction: column;
      gap: 3px;
      min-width: 0;
      cursor: pointer;
    }
    .v3-week-5col-cell.is-garde {
      border-color: #EF4444;
      background: #FEF2F2;
    }
    .v3-weekend-gardes-bar {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 6px;
      margin-bottom: 10px;
    }
    .v3-weekend-garde-pill {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding: 5px 8px;
      border-radius: 8px;
      background: #F8FAFC;
      border: 1px dashed #CBD5E1;
      cursor: pointer;
      font-size: 10px;
      min-width: 0;
    }
    .v3-weekend-garde-pill.is-garde {
      background: #FEF2F2;
      border: 1px solid #EF4444;
    }
    .v3-weekend-garde-pill.is-marie-garde {
      background: #FDF2F8;
      border: 1px solid #F472B6;
    }
    .ws-day.active {
      border-color: var(--primary);
      background: #E0F2FE;
      box-shadow: 0 0 0 1px var(--primary);
    }
    .ws-day.is-garde {
      border-color: #EF4444;
      background: #FEF2F2;
    }
    .ws-dow {
      font-size: 9px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--text-muted);
    }
    .ws-num {
      font-size: 12.5px;
      font-weight: 800;
      color: var(--text);
      line-height: 1.1;
      white-space: nowrap;
    }
    .ws-mon {
      font-size: 9px;
      font-weight: 700;
      color: var(--text-muted);
      margin-left: 1px;
    }
    .ws-day.active .ws-mon {
      color: var(--primary-dark);
    }
    .ws-month-sep {
      display: flex;
      align-items: center;
      justify-content: center;
      writing-mode: vertical-rl;
      transform: rotate(180deg);
      font-size: 8.5px;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--primary-dark);
      background: #E0F2FE;
      border: 1px solid #BAE6FD;
      border-radius: 7px;
      padding: 4px 3px;
      flex-shrink: 0;
      user-select: none;
    }
    .day-strip-month-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 10.5px;
      font-weight: 800;
      color: var(--primary-dark);
      text-transform: capitalize;
      padding: 0 4px 3px;
      letter-spacing: 0.02em;
    }
    .ws-vac {
      font-size: 7.5px;
      font-weight: 700;
      padding: 1px 4px;
      border-radius: 4px;
      max-width: 50px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .ws-cnt {
      font-size: 8px;
      font-weight: 700;
      color: var(--primary-dark);
    }

    /* SELECTEUR DE SEMAINES (CARTES RÉSUMÉES EN MODE SEMAINE) */
    .weeks-selector-row {
      display: flex;
      gap: 7px;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      padding: 2px 2px 8px;
      margin-bottom: 6px;
      scrollbar-width: none;
      width: 100%;
    }
    .weeks-selector-row::-webkit-scrollbar { display: none; }
    .week-sel-card {
      min-width: 118px;
      flex-shrink: 0;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 7px 9px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      cursor: pointer;
      transition: all 0.15s;
    }
    .week-sel-card.active {
      border-color: var(--primary);
      background: #E0F2FE;
      box-shadow: 0 0 0 1px var(--primary);
    }
    .week-sel-card.has-garde {
      border-color: #FCA5A5;
    }
    .wsc-title {
      font-size: 11px;
      font-weight: 800;
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .wsc-badges {
      display: flex;
      flex-wrap: wrap;
      gap: 3px;
    }
    .ws-teams { display:inline-block; white-space:nowrap; margin-top:2px; padding:1px 5px; border-radius:8px; background:#5B5FC7; color:#fff !important; font-size:9px; font-weight:800; text-decoration:none; line-height:1.5; touch-action:manipulation; }
    .wsc-tag {
      font-size: 8.5px;
      font-weight: 700;
      padding: 1px 5px;
      border-radius: 5px;
      white-space: nowrap;
    }
    .week-group-header {
      background: #F1F5F9;
      border: 1px solid var(--border);
      border-left: 3px solid var(--primary);
      border-radius: 9px;
      padding: 6px 11px;
      margin: 12px 0 7px;
      font-size: 11px;
      font-weight: 800;
      color: #0F172A;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    /* MODERN FLOATING BOTTOM DOCK (KPI STRIP + MAIN PAGES - LIGHT THEME) */
    .bottom-nav-wrap {
      position: fixed;
      bottom: 0;
      left: 0;
      right: 0;
      z-index: 200;
      padding: 0 10px calc(6px + var(--safe-bottom));
      pointer-events: none;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
    }
    .bottom-nav {
      pointer-events: auto;
      width: 100%;
      max-width: 500px;
      background: rgba(255, 255, 255, 0.96);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid #CBD5E1;
      border-radius: 18px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.12);
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      padding: 4px;
      gap: 4px;
    }
    .nav-item {
      border: none;
      background: transparent;
      color: var(--text-muted);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 3px;
      padding: 6px 4px;
      border-radius: 13px;
      font-size: 10px;
      font-weight: 700;
      cursor: pointer;
      position: relative;
      transition: all 0.15s ease;
    }
    .nav-item svg {
      width: 18px;
      height: 18px;
      stroke: currentColor;
      stroke-width: 2;
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .nav-item.active {
      color: #0369A1;
      background: #E0F2FE;
    }
    .nav-item.active svg {
      stroke: var(--primary);
    }
    .nav-badge {
      position: absolute;
      top: 2px;
      right: 22%;
      background: var(--primary);
      color: #fff;
      font-size: 8.5px;
      font-weight: 800;
      padding: 1px 5px;
      border-radius: 999px;
      line-height: 1.1;
    }

    /* BLOC / SUIVI OPÉRATOIRE (MATÉRIEL UTILISÉ & REMARQUES - LIGHT THEME) */
    .orbis-ok { display:inline-flex; align-items:center; gap:4px; padding:2px 8px; border-radius:999px; font-size:10.5px; font-weight:700; background:#F8FAFC; color:#64748B; border:1px solid #CBD5E1; white-space:nowrap; cursor:pointer; touch-action:manipulation; user-select:none; }
    .orbis-ok input { width:14px; height:14px; margin:0; accent-color:#0E7490; cursor:pointer; }
    .orbis-ok.checked { background:#ECFEFF; color:#0E7490; border-color:#67E8F9; }
    .cr-valide-badge { display:inline-flex; align-items:center; gap:3px; padding:2px 8px; border-radius:999px; font-size:10.5px; font-weight:700; background:#ECFDF5; color:#047857; border:1px solid #A7F3D0; white-space:nowrap; }
    .bloc-toggle-row {
      margin-top: 7px;
      display: flex;
      align-items: center;
      justify-content: flex-start;
      flex-wrap: wrap;
      gap: 6px;
    }
    .bloc-toggle-btn {
      border: 1px solid #BAE6FD;
      background: #F0F9FF;
      color: #0369A1;
      border-radius: 8px;
      padding: 4px 9px;
      font-size: 10.5px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .bloc-toggle-btn.cr-btn {
      border-color: #CBD5E1;
      background: #F8FAFC;
      color: #334155;
    }
    .bloc-toggle-btn.cr-primary {
      border-color: #A5B4FC;
      background: #EEF2FF;
      color: #4338CA;
    }
    .bloc-toggle-btn.copied {
      border-color: #86EFAC !important;
      background: #DCFCE7 !important;
      color: #15803D !important;
    }
    .bloc-toggle-btn.has-saved {
      border-color: #86EFAC;
      background: #F0FDF4;
      color: #15803D;
    }
    .bloc-toggle-btn:active {
      transform: scale(0.97);
    }
    .bloc-notes-box {
      margin-top: 6px;
      padding: 8px 10px;
      background: #F8FAFC;
      border: 1px solid #BAE6FD;
      border-radius: 9px;
      display: none;
      flex-direction: column;
      gap: 6px;
    }
    .bloc-notes-box.open {
      display: flex;
    }
    .bloc-notes-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 10.5px;
      font-weight: 800;
      color: var(--primary-dark);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .bloc-field-lbl {
      font-size: 10px;
      font-weight: 700;
      color: #64748B;
      margin-bottom: 2px;
      display: block;
    }
    /* ===== Cadran « Mes notes patients RI » ===== */
    .pnotes-card { margin: 14px 0 10px; background: #FFFBEB; border: 1px solid #FCD34D; border-radius: 12px; overflow: hidden; }
    .pnotes-head { display:flex; align-items:center; justify-content:space-between; gap:8px; padding:10px 12px; cursor:pointer; touch-action: manipulation; user-select:none; }
    .pnotes-head-title { font-size:13.5px; font-weight:800; color:#92400E; }
    .pnotes-head-count { font-size:11px; font-weight:700; color:#B45309; background:#FEF3C7; border-radius:999px; padding:1px 8px; margin-left:6px; }
    .pnotes-body { display:none; padding:0 12px 12px; }
    .pnotes-card.open .pnotes-body { display:block; }
    .pnotes-add { display:flex; flex-direction:column; gap:6px; padding:8px; background:#FFFFFF; border:1px dashed #FCD34D; border-radius:9px; margin-bottom:10px; }
    .pnotes-input { width:100%; box-sizing:border-box; font-size:16px; font-family:inherit; padding:7px 9px; border:1px solid #E5E7EB; border-radius:8px; background:#FFFFFF; color:#0F172A; outline:none; resize:vertical; }
    .pnotes-input:focus { border-color:#F59E0B; }
    .pnotes-add-btn { align-self:flex-end; background:#F59E0B; color:#FFFFFF; border:none; border-radius:8px; font-weight:800; font-size:13px; padding:7px 14px; cursor:pointer; touch-action: manipulation; }
    .pnote-item { background:#FFFFFF; border:1px solid #FDE68A; border-radius:9px; padding:8px; margin-bottom:8px; }
    .pnote-item.flash { box-shadow: 0 0 0 3px #F59E0B; }
    .pnote-top { display:flex; align-items:center; justify-content:space-between; gap:6px; margin-bottom:4px; min-width:0; }
    .pnote-name { font-size:13px; font-weight:800; color:var(--text); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .pnote-meta { font-size:10.5px; color:var(--text-muted); margin-bottom:5px; overflow-wrap:anywhere; }
    .pnote-del { background:none; border:none; font-size:15px; cursor:pointer; padding:2px 4px; flex-shrink:0; touch-action: manipulation; }
    .pnote-status { font-size:10.5px; color:#047857; min-height:13px; text-align:right; }
    .pnote-ev-line { margin-top:5px; font-size:11.5px; color:#92400E; background:#FFFBEB; border:1px solid #FDE68A; border-radius:7px; padding:4px 7px; cursor:pointer; white-space:pre-line; overflow-wrap:anywhere; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden; }
    html[data-theme="dark"] .pnotes-card { background:#1F1A0B; border-color:#78350F; }
    html[data-theme="dark"] .pnotes-head-title { color:#FCD34D; }
    html[data-theme="dark"] .pnotes-head-count { background:#451A03; color:#FCD34D; }
    html[data-theme="dark"] .pnotes-add, html[data-theme="dark"] .pnote-item { background:#131C31; border-color:#78350F; }
    html[data-theme="dark"] .pnotes-input { background:#0B1120; color:#E2E8F0; border-color:#334155; }
    html[data-theme="dark"] .pnote-ev-line { background:#1F1A0B; color:#FCD34D; border-color:#78350F; }
    .bloc-input {
      width: 100%;
      background: #FFFFFF;
      border: 1px solid #CBD5E1;
      border-radius: 7px;
      color: #0F172A;
      font-size: 12px;
      font-family: inherit;
      padding: 6px 8px;
      outline: none;
      resize: vertical;
    }
    .bloc-input:focus {
      border-color: var(--primary);
      box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.15);
    }
    .mat-chips-row {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      margin-bottom: 2px;
    }
    .mat-chip {
      border: 1px solid #BAE6FD;
      background: #FFFFFF;
      color: #0369A1;
      font-size: 10px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 999px;
      cursor: pointer;
      transition: all 0.12s ease;
    }
    .mat-chip:hover, .mat-chip:active {
      background: #E0F2FE;
      border-color: var(--primary);
      color: #0F172A;
    }
    .bloc-save-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 2px;
    }
    .bloc-save-status {
      font-size: 10.5px;
      color: #15803D;
      font-weight: 700;
    }
    .bloc-save-btn {
      border: 1px solid var(--primary);
      background: var(--primary);
      color: #FFFFFF;
      border-radius: 7px;
      padding: 4px 10px;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .bloc-save-btn:active {
      transform: scale(0.96);
    }

    /* MODAL (LIGHT THEME) */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(4px);
      z-index: 1000;
      display: none;
      align-items: flex-end;
      justify-content: center;
    }
    .modal-backdrop.open { display: flex; }
    .modal-sheet {
      width: 100%;
      max-width: 640px;
      max-height: 88vh;
      background: #FFFFFF;
      border-top: 1px solid var(--border);
      border-radius: 22px 22px 0 0;
      padding: 14px 16px calc(22px + var(--safe-bottom));
      overflow-y: auto;
      box-shadow: 0 -10px 30px rgba(15, 23, 42, 0.15);
    }
    .sheet-handle {
      width: 40px;
      height: 4px;
      border-radius: 999px;
      background: #CBD5E1;
      margin: 0 auto 12px;
    }
    .detail-block {
      background: #F8FAFC;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 12px;
      margin-bottom: 8px;
    }
    .detail-label {
      font-size: 9.5px;
      font-weight: 800;
      text-transform: uppercase;
      color: var(--text-muted);
      margin-bottom: 3px;
    }
    .detail-value {
      font-size: 13px;
      line-height: 1.4;
      color: #0F172A;
    }
    .quick-actions {
      display: flex;
      gap: 8px;
      margin: 10px 0;
      flex-wrap: wrap;
    }
    .action-btn {
      flex: 1;
      min-width: 100px;
      height: 38px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--bg-elevated);
      color: var(--text);
      font-size: 12px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      text-decoration: none;
      cursor: pointer;
    }
    .action-btn.primary {
      background: var(--primary);
      border-color: var(--primary-dark);
      color: #fff;
    }
    .empty-state {
      text-align: center;
      padding: 18px 12px;
      color: var(--text-muted);
      font-size: 12px;
      background: var(--bg-card);
      border: 1px dashed var(--border);
      border-radius: 11px;
    }

    /* PULL-TO-REFRESH (UNIQUEMENT LA FLÈCHE QUI TOURNE) */
    .ptr-indicator {
      position: fixed;
      top: calc(env(safe-area-inset-top, 0px) + 12px);
      left: 50%;
      transform: translate(-50%, -70px);
      z-index: 260;
      pointer-events: none;
      opacity: 0;
      transition: transform 0.22s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.2s ease;
    }
    .ptr-indicator.pulling {
      transition: none;
    }
    .ptr-spinner {
      width: 38px;
      height: 38px;
      border-radius: 50%;
      background: #FFFFFF;
      border: 1px solid #BAE6FD;
      box-shadow: 0 6px 18px rgba(15, 23, 42, 0.15);
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--primary);
    }
    @keyframes ptrSpin {
      from { transform: rotate(0deg); }
      to { transform: rotate(360deg); }
    }
    .ptr-indicator.refreshing #ptr-svg,
    .btn-sync-arrow.spinning svg {
      animation: ptrSpin 0.7s linear infinite;
    }
/*__BLOC_CHECKLIST_CSS__*/
    /* DARK THEME */
    html[data-theme="dark"] {
      --bg: #0B1120;
      --bg-card: #131C31;
      --bg-elevated: #1E293B;
      --border: #334155;
      --text: #F8FAFC;
      --text-muted: #94A3B8;
      --primary: #38BDF8;
      --primary-dark: #0284C7;
      color-scheme: dark;
    }
    html[data-theme="dark"] #lock-screen {
      background: radial-gradient(circle at 50% 20%, #0F172A 0%, #0B1120 75%);
    }
    html[data-theme="dark"] .lock-card {
      background: #131C31;
      border-color: #334155;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
    }
    html[data-theme="dark"] .lock-title,
    html[data-theme="dark"] .brand-text h1,
    html[data-theme="dark"] .kpi-val,
    html[data-theme="dark"] .date-nav-title,
    html[data-theme="dark"] .event-patient,
    html[data-theme="dark"] .week-day-name,
    html[data-theme="dark"] .month-day-num,
    html[data-theme="dark"] .week-group-header,
    html[data-theme="dark"] .detail-value {
      color: var(--text);
    }
    html[data-theme="dark"] .pin-kbd-input {
      background: #0B1120;
      color: var(--text);
      border-color: var(--primary);
    }
    html[data-theme="dark"] .app-header {
      background: rgba(15, 23, 42, 0.92);
      border-bottom-color: var(--border);
      box-shadow: 0 1px 6px rgba(0, 0, 0, 0.35);
    }
    html[data-theme="dark"] .btn-icon {
      background: #1E293B;
      color: #F8FAFC;
      border-color: #334155;
    }
    html[data-theme="dark"] .btn-icon:active {
      background: #334155;
    }
    html[data-theme="dark"] .kpi-strip,
    html[data-theme="dark"] .bottom-nav {
      background: rgba(19, 28, 49, 0.95);
      border-color: #334155;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
    }
    html[data-theme="dark"] .kpi-box {
      background: #0F172A;
      border-color: #1E293B;
    }
    html[data-theme="dark"] .kpi-box.active {
      background: rgba(56, 189, 248, 0.16);
      border-color: var(--primary);
    }
    html[data-theme="dark"] .kpi-box.active .kpi-lbl {
      color: #7DD3FC;
    }
    html[data-theme="dark"] .nav-item.active {
      color: #38BDF8;
      background: rgba(56, 189, 248, 0.15);
    }
    html[data-theme="dark"] .segmented {
      background: #0F172A;
      border-color: #334155;
    }
    html[data-theme="dark"] .seg-btn.active {
      background: #1E293B;
      color: #F8FAFC;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
    }
    html[data-theme="dark"] .date-nav-sub {
      color: #FBBF24;
    }
    html[data-theme="dark"] .garde-strip-lbl {
      background: rgba(239, 68, 68, 0.15);
      color: #FCA5A5;
      border-color: rgba(239, 68, 68, 0.35);
    }
    html[data-theme="dark"] .garde-chip {
      background: #131C31;
      color: #FCA5A5;
      border-color: rgba(239, 68, 68, 0.35);
    }
    html[data-theme="dark"] .garde-chip.active {
      background: #DC2626;
      color: #FFFFFF;
      border-color: #EF4444;
    }
    html[data-theme="dark"] .garde-strip-lbl-marie {
      background: rgba(219, 39, 119, 0.18);
      color: #F9A8D4;
      border-color: #EC4899;
    }
    html[data-theme="dark"] .garde-chip-marie {
      background: #131C31;
      color: #F9A8D4;
      border-color: #EC4899;
    }
    html[data-theme="dark"] .garde-chip-marie.active {
      background: #DB2777;
      color: #FFFFFF;
      border-color: #F472B6;
    }
    html[data-theme="dark"] .post-tdm-achard { background: rgba(6, 182, 212, 0.16); color: #67E8F9; border-color: rgba(6, 182, 212, 0.35); }
    html[data-theme="dark"] .post-gestes     { background: rgba(249, 115, 22, 0.16); color: #FDBA74; border-color: rgba(249, 115, 22, 0.35); }
    html[data-theme="dark"] .post-cs         { background: rgba(99, 102, 241, 0.18); color: #A5B4FC; border-color: rgba(99, 102, 241, 0.35); }
    html[data-theme="dark"] .post-echo       { background: rgba(16, 185, 129, 0.16); color: #6EE7B7; border-color: rgba(16, 185, 129, 0.35); }
    html[data-theme="dark"] .post-irm        { background: rgba(168, 85, 247, 0.18); color: #D8B4FE; border-color: rgba(168, 85, 247, 0.35); }
    html[data-theme="dark"] .post-sau        { background: rgba(14, 165, 233, 0.16); color: #7DD3FC; border-color: rgba(14, 165, 233, 0.35); }
    html[data-theme="dark"] .post-staff      { background: rgba(234, 179, 8, 0.16); color: #FDE047; border-color: rgba(234, 179, 8, 0.35); }
    html[data-theme="dark"] .post-liberal    { background: rgba(245, 158, 11, 0.16); color: #FCD34D; border-color: rgba(245, 158, 11, 0.35); }
    html[data-theme="dark"] .post-libre      { background: rgba(148, 163, 184, 0.12); color: #94A3B8; border-color: #475569; }
    html[data-theme="dark"] .post-closed     { background: rgba(239, 68, 68, 0.14); color: #FCA5A5; border-color: rgba(239, 68, 68, 0.35); }
    html[data-theme="dark"] .post-marie      { background: rgba(219, 39, 119, 0.2); color: #F9A8D4; border-color: #EC4899; }
    html[data-theme="dark"] .garde-banner {
      background: #131C31;
      color: var(--text);
      border-color: var(--border);
    }
    html[data-theme="dark"] .garde-banner.is-me {
      background: linear-gradient(135deg, rgba(220, 38, 38, 0.22), rgba(234, 88, 12, 0.15));
      border-color: #EF4444;
      color: #FECACA;
    }
    html[data-theme="dark"] .garde-banner.is-marie {
      background: linear-gradient(135deg, rgba(219, 39, 119, 0.22), rgba(225, 29, 72, 0.15));
      border-color: #EC4899;
      color: #FBCFE8;
    }
    html[data-theme="dark"] .event-card.type-acte     { background: linear-gradient(90deg, rgba(225,29,72,0.14) 0%, #131C31 40%); }
    html[data-theme="dark"] .event-card.type-biopsie  { background: linear-gradient(90deg, rgba(124,58,237,0.15) 0%, #131C31 40%); }
    html[data-theme="dark"] .event-card.type-cs       { background: linear-gradient(90deg, rgba(37,99,235,0.15) 0%, #131C31 40%); }
    html[data-theme="dark"] .event-card.type-img      { background: linear-gradient(90deg, rgba(13,148,136,0.15) 0%, #131C31 40%); }
    html[data-theme="dark"] .event-card.type-img-compact { background: linear-gradient(90deg, rgba(13,148,136,0.14) 0%, #131C31 45%); }
    html[data-theme="dark"] .event-card.type-mail-rdv { background: linear-gradient(90deg, rgba(217,119,6,0.16) 0%, #131C31 45%); }
    html[data-theme="dark"] .event-card.type-marie-garde {
      border-color: #EC4899;
      border-left-color: #DB2777;
      background: linear-gradient(90deg, rgba(219, 39, 119, 0.22) 0%, #131C31 100%);
    }
    html[data-theme="dark"] .event-time-badge {
      background: #1E293B;
      color: #E2E8F0;
      border-color: #334155;
    }
    html[data-theme="dark"] .pill-acte     { background: rgba(225, 29, 72, 0.2); color: #FDA4AF; border-color: rgba(225, 29, 72, 0.4); }
    html[data-theme="dark"] .pill-biopsie  { background: rgba(124, 58, 237, 0.22); color: #DDD6FE; border-color: rgba(124, 58, 237, 0.45); }
    html[data-theme="dark"] .pill-cs       { background: rgba(37, 99, 235, 0.22); color: #93C5FD; border-color: rgba(37, 99, 235, 0.45); }
    html[data-theme="dark"] .pill-img      { background: rgba(13, 148, 136, 0.22); color: #5EEAD4; border-color: rgba(13, 148, 136, 0.45); }
    html[data-theme="dark"] .pill-mail-rdv { background: rgba(217, 119, 6, 0.22); color: #FCD34D; border-color: rgba(217, 119, 6, 0.45); }
    html[data-theme="dark"] .pill-live     { background: rgba(2, 132, 199, 0.22); color: #7DD3FC; border-color: rgba(2, 132, 199, 0.45); }
    html[data-theme="dark"] .pill-aphp     { background: rgba(124, 58, 237, 0.22); color: #DDD6FE; border-color: rgba(124, 58, 237, 0.45); }
    html[data-theme="dark"] .pill-whatsapp { background: rgba(22, 163, 74, 0.22); color: #86EFAC; border-color: rgba(22, 163, 74, 0.45); }
    html[data-theme="dark"] .pill-imessage { background: rgba(37, 99, 235, 0.22); color: #93C5FD; border-color: rgba(37, 99, 235, 0.45); }
    html[data-theme="dark"] .pill-success  { background: rgba(22, 163, 74, 0.22); color: #86EFAC; border-color: rgba(22, 163, 74, 0.45); }
    html[data-theme="dark"] .pill-danger   { background: rgba(220, 38, 38, 0.22); color: #FCA5A5; border-color: rgba(220, 38, 38, 0.45); }
    html[data-theme="dark"] .pill-warn     { background: rgba(217, 119, 6, 0.22); color: #FCD34D; border-color: rgba(217, 119, 6, 0.45); }
    html[data-theme="dark"] .event-ipp {
      background: rgba(56, 189, 248, 0.15);
      color: #7DD3FC;
      border-color: rgba(56, 189, 248, 0.35);
    }
    html[data-theme="dark"] .event-title {
      color: #CBD5E1;
    }
    html[data-theme="dark"] .doc-tag {
      background: #1E293B;
      color: #CBD5E1;
      border-color: #334155;
    }
    html[data-theme="dark"] .doc-tag.is-tl {
      background: rgba(56, 189, 248, 0.16);
      color: #7DD3FC;
      border-color: rgba(56, 189, 248, 0.4);
    }
    html[data-theme="dark"] .alert-anticoag {
      background: rgba(220, 38, 38, 0.16);
      border-color: rgba(239, 68, 68, 0.4);
      color: #FCA5A5;
    }
    html[data-theme="dark"] .month-cell.other-month {
      background: #0B1120;
    }
    html[data-theme="dark"] .month-cell.selected {
      background: rgba(56, 189, 248, 0.15);
      border-color: var(--primary);
    }
    html[data-theme="dark"] .month-cell.is-tl-garde,
    html[data-theme="dark"] .ws-day.is-garde,
    html[data-theme="dark"] .v3-week-5col-cell.is-garde {
      background: rgba(220, 38, 38, 0.18) !important;
      border-color: #EF4444 !important;
    }
    html[data-theme="dark"] .month-cell.is-marie-garde,
    html[data-theme="dark"] .ws-day.is-marie-garde {
      background: rgba(219, 39, 119, 0.18) !important;
      border-color: #EC4899 !important;
    }
    @media (min-width: 768px) {
      html[data-theme="dark"] .month-cell:hover {
        background: #1E293B;
        border-color: #38BDF8;
      }
      html[data-theme="dark"] .month-desk-cnt {
        background: rgba(56, 189, 248, 0.18);
        color: #7DD3FC;
      }
      html[data-theme="dark"] .month-desk-vacs {
        border-bottom-color: #334155;
      }
      html[data-theme="dark"] .month-desk-ev {
        background: #0F172A;
        color: #F8FAFC;
      }
      html[data-theme="dark"] .month-desk-ev.type-acte        { background: rgba(225, 29, 72, 0.18); }
      html[data-theme="dark"] .month-desk-ev.type-biopsie     { background: rgba(124, 58, 237, 0.18); }
      html[data-theme="dark"] .month-desk-ev.type-cs          { background: rgba(37, 99, 235, 0.18); }
      html[data-theme="dark"] .month-desk-ev.type-img         { background: rgba(13, 148, 136, 0.18); }
      html[data-theme="dark"] .month-desk-ev.type-mail-rdv    { background: rgba(217, 119, 6, 0.18); }
      html[data-theme="dark"] .month-desk-ev.type-marie-garde { background: rgba(219, 39, 119, 0.22); color: #F9A8D4; }
    }
    html[data-theme="dark"] .chip {
      color: #CBD5E1;
    }
    html[data-theme="dark"] .chip.active {
      background: var(--primary);
      color: #0B1120;
      border-color: var(--primary);
    }
    html[data-theme="dark"] .ws-day.is-weekend {
      background: rgba(148, 163, 184, 0.08);
      border-color: rgba(148, 163, 184, 0.28);
    }
    html[data-theme="dark"] .ws-day.is-weekend .ws-dow,
    html[data-theme="dark"] .ws-day.is-weekend .ws-num,
    html[data-theme="dark"] .ws-day.is-weekend .ws-cnt {
      color: #94A3B8;
    }
    html[data-theme="dark"] .v3-week-5col-cell {
      background: var(--bg-card);
    }
    html[data-theme="dark"] .v3-weekend-garde-pill {
      background: rgba(148, 163, 184, 0.08);
      border-color: rgba(148, 163, 184, 0.28);
    }
    html[data-theme="dark"] .v3-weekend-garde-pill.is-garde {
      background: rgba(220, 38, 38, 0.18);
      border-color: #EF4444;
    }
    html[data-theme="dark"] .v3-weekend-garde-pill.is-marie-garde {
      background: rgba(219, 39, 119, 0.18);
      border-color: #EC4899;
    }
    html[data-theme="dark"] .ws-day.active,
    html[data-theme="dark"] .week-sel-card.active {
      background: rgba(56, 189, 248, 0.16);
      border-color: var(--primary);
    }
    html[data-theme="dark"] .ws-day.active .ws-mon,
    html[data-theme="dark"] .day-strip-month-header,
    html[data-theme="dark"] .ws-cnt {
      color: #7DD3FC;
    }
    html[data-theme="dark"] .ws-month-sep {
      background: rgba(56, 189, 248, 0.15);
      border-color: rgba(56, 189, 248, 0.35);
      color: #7DD3FC;
    }
    html[data-theme="dark"] .week-group-header {
      background: #1E293B;
    }
    html[data-theme="dark"] .bloc-toggle-btn {
      background: rgba(56, 189, 248, 0.14);
      border-color: rgba(56, 189, 248, 0.35);
      color: #7DD3FC;
    }
    html[data-theme="dark"] .bloc-toggle-btn.cr-btn {
      background: #1E293B;
      border-color: #334155;
      color: #CBD5E1;
    }
    html[data-theme="dark"] .bloc-toggle-btn.cr-primary {
      background: rgba(99, 102, 241, 0.2);
      border-color: rgba(129, 140, 248, 0.45);
      color: #A5B4FC;
    }
    html[data-theme="dark"] .bloc-toggle-btn.copied {
      background: rgba(22, 163, 74, 0.25) !important;
      border-color: #4ADE80 !important;
      color: #86EFAC !important;
    }
    html[data-theme="dark"] .bloc-toggle-btn.has-saved {
      background: rgba(22, 163, 74, 0.18);
      border-color: rgba(74, 222, 128, 0.4);
      color: #86EFAC;
    }
    html[data-theme="dark"] .bloc-notes-box {
      background: #0F172A;
      border-color: #334155;
    }
    html[data-theme="dark"] .bloc-input {
      background: #131C31;
      border-color: #334155;
      color: #F8FAFC;
    }
    html[data-theme="dark"] .mat-chip {
      background: #131C31;
      border-color: rgba(56, 189, 248, 0.35);
      color: #7DD3FC;
    }
    html[data-theme="dark"] .mat-chip:hover,
    html[data-theme="dark"] .mat-chip:active {
      background: rgba(56, 189, 248, 0.2);
      color: #F8FAFC;
    }
    html[data-theme="dark"] .bloc-save-status {
      color: #4ADE80;
    }
    html[data-theme="dark"] .modal-backdrop {
      background: rgba(2, 6, 23, 0.72);
    }
    html[data-theme="dark"] .modal-sheet {
      background: #131C31;
      border-top-color: #334155;
      box-shadow: 0 -10px 35px rgba(0, 0, 0, 0.6);
    }
    html[data-theme="dark"] .sheet-handle {
      background: #475569;
    }
    html[data-theme="dark"] .detail-block {
      background: #0F172A;
      border-color: #334155;
    }
    .marie-ev-title { color: #9D174D; font-size: 11.5px; font-weight: 700; }
    .marie-ev-sub { color: #BE185D; font-size: 10.5px; font-weight: 700; }
    .marie-ev-meta { color: #9D174D; font-size: 10px; }
    .marie-ev-rem { font-size: 10px; color: #831843; margin-top: 2px; font-weight: 600; }
    .mail-ev-rem { font-size: 11px; color: #B45309; margin-top: 4px; font-weight: 600; }
    .vac-card-we { background: #FFF1F2; border-color: #FECDD3; margin-bottom: 8px; }
    .vac-card-we .vac-period { color: #BE123C; }
    .vac-card-we-body { font-size: 12px; color: #881337; font-weight: 700; }
    .we-pill-day { font-weight: 800; color: var(--text-muted); }
    .we-pill-doc { font-weight: 700; color: var(--text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .v3-weekend-garde-pill.is-garde .we-pill-day,
    .v3-weekend-garde-pill.is-garde .we-pill-doc { color: #BE123C; }
    .v3-weekend-garde-pill.is-marie-garde .we-pill-day,
    .v3-weekend-garde-pill.is-marie-garde .we-pill-doc { color: #9D174D; }
    .ev-body-txt { color: #334155; }
    .ev-rep-txt { color: #15803D; }
    .ann-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 12px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px 10px;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
      overflow-wrap: anywhere;
    }
    .ann-main { flex: 1 1 220px; min-width: 0; }
    .ann-actions {
      flex: 0 1 auto; max-width: 100%; min-width: 0;
      display: flex; flex-direction: column; align-items: flex-end; gap: 4px;
    }
    .ann-actions-row { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; justify-content: flex-end; }
    .ann-role-list { list-style: none; margin: 4px 0 0; padding: 0; display: grid; gap: 2px; }
    .ann-role-list li { font-size: 11px; color: var(--text-muted); line-height: 1.35; }
    .ann-role-list li strong { color: var(--text); font-weight: 700; font-variant-numeric: tabular-nums; }
    @media (max-width: 560px) {
      .ann-actions { flex-basis: 100%; flex-direction: row; flex-wrap: wrap; align-items: center; justify-content: flex-start; }
      .ann-actions-row { justify-content: flex-start; }
    }
    .ann-call-btn {
      text-decoration: none;
      background: #F0F9FF;
      border: 1px solid #7DD3FC;
      color: #0369A1;
      font-weight: 800;
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 9px;
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }
    .ann-dect-badge {
      background: #FFFBEB;
      border: 1px solid #FCD34D;
      color: #B45309;
      font-weight: 800;
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 9px;
    }
    .ann-short-badge {
      font-size: 10px;
      font-weight: 700;
      color: var(--text-muted);
      background: var(--bg-elevated);
      padding: 2px 7px;
      border-radius: 6px;
      border: 1px solid var(--border);
      white-space: normal;
      max-width: 100%;
    }
    .ann-call-btn, .ann-dect-badge { touch-action: manipulation; white-space: nowrap; }
    html[data-theme="dark"] .marie-ev-title { color: #F9A8D4; }
    html[data-theme="dark"] .marie-ev-sub { color: #F472B6; }
    html[data-theme="dark"] .marie-ev-meta { color: #FBCFE8; }
    html[data-theme="dark"] .marie-ev-rem { color: #F9A8D4; }
    html[data-theme="dark"] .mail-ev-rem { color: #FCD34D; }
    html[data-theme="dark"] .vac-card-we { background: rgba(225, 29, 72, 0.14); border-color: rgba(244, 63, 94, 0.35); }
    html[data-theme="dark"] .vac-card-we .vac-period { color: #FDA4AF; }
    html[data-theme="dark"] .vac-card-we-body { color: #FECDD3; }
    html[data-theme="dark"] .we-pill-day { color: #FDA4AF; }
    html[data-theme="dark"] .we-pill-doc { color: #FECDD3; }
    html[data-theme="dark"] .ev-body-txt { color: #CBD5E1; }
    html[data-theme="dark"] .ev-rep-txt { color: #4ADE80; }
    html[data-theme="dark"] .ann-call-btn {
      background: rgba(56, 189, 248, 0.16);
      border-color: rgba(56, 189, 248, 0.4);
      color: #7DD3FC;
    }
    html[data-theme="dark"] .ann-dect-badge {
      background: rgba(245, 158, 11, 0.16);
      border-color: rgba(245, 158, 11, 0.4);
      color: #FCD34D;
    }
    html[data-theme="dark"] .ptr-spinner {
      background: #1E293B;
      border-color: #38BDF8;
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.45);
    }
  </style>
  <script>
    (function() {
      try {
        var savedTheme = localStorage.getItem("cochin_theme_v1");
        if (savedTheme === "dark") {
          document.documentElement.setAttribute("data-theme", "dark");
          var meta = document.querySelector('meta[name="theme-color"]');
          if (meta) meta.setAttribute("content", "#0B1120");
        }
      } catch (_) {}
    })();
  </script>
</head>
<body>

  <!-- PULL TO REFRESH ARROW -->
  <div id="ptr-indicator" class="ptr-indicator" aria-hidden="true">
    <div class="ptr-spinner">
      <svg id="ptr-svg" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 12a9 9 0 1 1-2.64-6.36"/>
        <polyline points="21 3 21 9 15 9"/>
      </svg>
    </div>
  </div>

  <!-- ÉCRAN DE VERROUILLAGE (code d'accès vérifié côté serveur) -->
  <div id="lock-screen">
    <div class="lock-card">
      <div class="lock-logo"><img src="icon.svg?v=3" alt="Cochin RI" /></div>
      <h2 class="lock-title">Cochin Radiologie B</h2>
      <p class="lock-sub">Dr Thomas Lefevre</p>
      <form class="pin-form" onsubmit="submitPinForm(event)">
        <input
          type="password"
          id="pin-kbd-input"
          class="pin-kbd-input"
          maxlength="20"
          placeholder="Code d'accès"
          autocomplete="off"
          autocapitalize="none"
          autocorrect="off"
          spellcheck="false"
          autofocus
          oninput="onPinInputChange(this)"
        />
        <button type="submit" class="pin-submit-btn">Déverrouiller</button>
      </form>
      <div class="lock-error" id="lock-error"></div>
    </div>
  </div>

  <!-- HEADER -->
  <header class="app-header">
    <div class="brand">
      <div class="brand-badge"><img src="icon.svg?v=3" alt="Cochin RI" /></div>
      <div class="brand-text">
        <h1>Cochin Radio B</h1>
        <p id="sync-status-text">Synchronisé</p>
      </div>
    </div>
    <div class="header-actions">
      <button class="btn-icon" onclick="goToday()">Auj.</button>
      <button class="btn-icon" id="btn-theme-toggle" onclick="toggleDarkMode()" aria-label="Basculer le mode sombre" title="Mode sombre / clair">
        <svg id="icon-theme-moon" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
        </svg>
        <svg id="icon-theme-sun" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="display:none;">
          <circle cx="12" cy="12" r="5"/>
          <line x1="12" y1="1" x2="12" y2="3"/>
          <line x1="12" y1="21" x2="12" y2="23"/>
          <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/>
          <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>
          <line x1="1" y1="12" x2="3" y2="12"/>
          <line x1="21" y1="12" x2="23" y2="12"/>
          <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/>
          <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
        </svg>
      </button>
      <button class="btn-icon btn-sync-arrow" id="btn-sync-arrow" onclick="syncFromCloud(true)" aria-label="Actualiser">
        <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 12a9 9 0 1 1-2.64-6.36"/>
          <polyline points="21 3 21 9 15 9"/>
        </svg>
      </button>
    </div>
  </header>

  <main class="main-content">

    <!-- TAB 1 : AGENDA -->
    <section id="tab-agenda">
      <div class="agenda-controls">
        <div class="segmented">
          <button class="seg-btn scope-active" id="scope-btn-mine" onclick="setAgendaScope('mine')">Mon agenda (TL)</button>
          <button class="seg-btn" id="scope-btn-all" onclick="setAgendaScope('all')">Chefs</button>
        </div>
        <div class="segmented">
          <button class="seg-btn active" id="view-btn-day" onclick="setCalendarView('day')">Jour</button>
          <button class="seg-btn" id="view-btn-week" onclick="setCalendarView('week')">Semaine</button>
          <button class="seg-btn" id="view-btn-month" onclick="setCalendarView('month')">Mois</button>
        </div>
      </div>

      <div class="date-nav">
        <button class="nav-arrow" onclick="navigatePeriod(-1)">‹</button>
        <div class="date-nav-center" onclick="goToday()">
          <div class="date-nav-title" id="period-title">Lundi 2 Novembre 2026</div>
          <div class="date-nav-sub" id="period-sub"></div>
        </div>
        <button class="nav-arrow" onclick="navigatePeriod(1)">›</button>
      </div>

      <!-- Barre défilable des jours (mode Jour) ou des semaines (mode Semaine) -->
      <div id="week-strip-container"></div>

      <div class="garde-strip" id="my-gardes-strip"></div>

      <div id="calendar-container"></div>

      <!-- Cadran « Mes notes patients RI » (notes libres par patient, synchronisées) -->
      <div id="pnotes-panel"></div>
    </section>

    <!-- TAB 2 : ACTIVITÉ FUSIONNÉE (ACTES & CONSULTATIONS) -->
    <section id="tab-activite" style="display:none;">
      <div class="agenda-controls">
        <div class="segmented">
          <button class="seg-btn scope-active" id="act-scope-mine" onclick="setActiviteScope('mine')">Mes patients (TL)</button>
          <button class="seg-btn" id="act-scope-all" onclick="setActiviteScope('all')">Tout le service</button>
        </div>
        <div class="segmented" id="activite-mode-bar">
          <button class="seg-btn active" id="act-mode-actes" onclick="setActiviteMode('actes')">Actes & Bio</button>
          <button class="seg-btn" id="act-mode-cs" onclick="setActiviteMode('cs')">Consultations</button>
          <button class="seg-btn" id="act-mode-both" onclick="setActiviteMode('both')">Tout</button>
          <button class="seg-btn" id="act-mode-todo" onclick="setActiviteMode('todo')">À planifier</button>
        </div>
      </div>

      <div class="chips-row" id="activite-subchips"></div>
      <div id="activite-list-container"></div>
    </section>

    <!-- PAGE 3A : DEMANDES D'AVIS INTERVENTIONNEL -->
    <section id="tab-avis-interv" style="display:none;">
      <div class="agenda-controls">
        <div class="segmented">
          <button class="seg-btn active" id="page-btn-interv-1" onclick="switchTab('avis-interv')">🔪 Avis Interventionnel</button>
          <button class="seg-btn" id="page-btn-diag-1" onclick="switchTab('avis-diag')">🩻 Avis Diagnostic →</button>
        </div>
      </div>
      <div class="search-box">
        <span class="search-icon">⌕</span>
        <input type="text" class="search-input" id="avis-interv-search" placeholder="Rechercher un avis interventionnel (patient, IPP, geste...)" oninput="renderAvisTab()" />
      </div>
      <div class="chips-row">
        <button class="chip active" id="flt-avis-interv-non" onclick="setAvisIntervFilter('Non répondu')">Non répondu</button>
        <button class="chip" id="flt-avis-interv-all" onclick="setAvisIntervFilter('all')">Tous</button>
        <button class="chip" id="flt-avis-interv-oui" onclick="setAvisIntervFilter('Répondu')">Répondu</button>
        <button class="chip" id="btn-avis-interv-sort" onclick="toggleAvisSortOrder()" style="margin-left:auto;" title="Changer le sens de tri chronologique">🔽 Plus récents</button>
      </div>
      <div id="avis-interv-list-container"></div>
    </section>

    <!-- PAGE 3B : DEMANDES D'AVIS DIAGNOSTIC -->
    <section id="tab-avis-diag" style="display:none;">
      <div class="agenda-controls">
        <div class="segmented">
          <button class="seg-btn" id="page-btn-interv-2" onclick="switchTab('avis-interv')">← 🔪 Avis Interventionnel</button>
          <button class="seg-btn active" id="page-btn-diag-2" onclick="switchTab('avis-diag')">🩻 Avis Diagnostic</button>
        </div>
      </div>
      <div class="search-box">
        <span class="search-icon">⌕</span>
        <input type="text" class="search-input" id="avis-diag-search" placeholder="Rechercher un avis diagnostic (patient, IPP, imagerie...)" oninput="renderAvisTab()" />
      </div>
      <div class="chips-row">
        <button class="chip active" id="flt-avis-diag-non" onclick="setAvisDiagFilter('Non répondu')">Non répondu</button>
        <button class="chip" id="flt-avis-diag-all" onclick="setAvisDiagFilter('all')">Tous</button>
        <button class="chip" id="flt-avis-diag-oui" onclick="setAvisDiagFilter('Répondu')">Répondu</button>
        <button class="chip" id="btn-avis-diag-sort" onclick="toggleAvisSortOrder()" style="margin-left:auto;" title="Changer le sens de tri chronologique">🔽 Plus récents</button>
      </div>
      <div id="avis-diag-list-container"></div>
    </section>

    <!-- TAB 4 : QUESTIONS & MAILS PERSO (LIVE.FR, AP-HP, WHATSAPP & IMESSAGE) -->
    <section id="tab-perso" style="display:none;">
      <div class="chips-row">
        <button class="chip active" id="flt-perso-non" onclick="setPersoFilter('Non répondu')">À répondre</button>
        <button class="chip" id="flt-perso-all" onclick="setPersoFilter('all')">Tous</button>
        <button class="chip" id="flt-perso-oui" onclick="setPersoFilter('Répondu')">Répondu</button>
        <button class="chip" id="flt-perso-rcp" onclick="setPersoFilter('RCP')">🧾 Missions RCP</button>
        <button class="chip" id="flt-perso-whatsapp" onclick="setPersoFilter('WhatsApp')">WhatsApp</button>
        <button class="chip" id="flt-perso-imessage" onclick="setPersoFilter('iMessage')">iMessage</button>
        <button class="chip" id="flt-perso-live" onclick="setPersoFilter('Live.fr')">Live.fr</button>
        <button class="chip" id="flt-perso-aphp" onclick="setPersoFilter('AP-HP')">AP-HP</button>
      </div>
      <div id="perso-list-container"></div>
    </section>

    <!-- TAB 5 : SUIVI OPÉRATOIRE & BIOPSIES (DR T. LEFÈVRE) -->
    <section id="tab-suivi" style="display:none;">
      <div class="search-box">
        <span class="search-icon">⌕</span>
        <input type="text" class="search-input" id="suivi-search" placeholder="Rechercher patient, IPP, geste, matériel..." oninput="renderSuiviTab()" />
      </div>
      <div class="chips-row">
        <button class="chip active" id="flt-suivi-done" onclick="setSuiviFilter('done')">Traités</button>
        <button class="chip" id="flt-suivi-upcoming" onclick="setSuiviFilter('upcoming')">À venir</button>
        <button class="chip" id="flt-suivi-cs_suivi" onclick="setSuiviFilter('cs_suivi')">CS de suivi</button>
      </div>
      <div id="suivi-list-container"></div>
    </section>

    <!-- TAB 5b : CHECK-LIST MATÉRIEL DE BLOC -->
    <section id="tab-bloc" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
        <div style="min-width:0;">
          <div style="font-size:15px; font-weight:800; color:var(--text);">🧰 Matériel spécifique de bloc</div>
          <div style="font-size:11px; color:var(--text-muted);">Sondes d'ablation, électrodes + bléomycine, ciment, vis, kits — besoins & stock</div>
        </div>
        <button class="chip bloc-print-btn" style="flex-shrink:0;" onclick="blocPrint()">🖨️ Imprimer</button>
      </div>
      <div class="search-box">
        <span class="search-icon">⌕</span>
        <input type="text" class="search-input" id="bloc-search" placeholder="Rechercher patient, IPP, geste..." oninput="renderBlocTab()" />
      </div>
      <div class="chips-row">
        <button class="chip" id="flt-bloc-h7" onclick="setBlocHorizon(7)">7 j</button>
        <button class="chip" id="flt-bloc-h14" onclick="setBlocHorizon(14)">2 sem.</button>
        <button class="chip" id="flt-bloc-h30" onclick="setBlocHorizon(30)">1 mois</button>
        <button class="chip active" id="flt-bloc-h90" onclick="setBlocHorizon(90)">3 mois</button>
        <button class="chip" id="flt-bloc-h180" onclick="setBlocHorizon(180)">6 mois</button>
      </div>
      <div class="chips-row">
        <button class="chip active" id="flt-bloc-mine" onclick="setBlocScope('mine')">Mes gestes</button>
        <button class="chip" id="flt-bloc-all" onclick="setBlocScope('all')">Tout le service</button>
        <button class="chip" id="flt-bloc-heavy" onclick="toggleBlocHeavy()">+ Infiltrations / ponctions</button>
      </div>
      <div id="bloc-list-container"></div>
    </section>

    <!-- TAB 6 : DOSSIERS PATIENTS -->
    <section id="tab-patients" style="display:none;">
      <div class="search-box">
        <span class="search-icon">⌕</span>
        <input type="text" class="search-input" id="patient-search" placeholder="Rechercher nom, IPP, acte, médecin..." oninput="renderPatientsTab()" />
      </div>
      <div class="chips-row">
        <button class="chip active" id="flt-pat-all" onclick="setPatientFilter('all')">Tous</button>
        <button class="chip" id="flt-pat-todo" onclick="setPatientFilter('À planifier')">À planifier</button>
        <button class="chip" id="flt-pat-irm" onclick="setPatientFilter('En attente IRM')">Attente IRM</button>
        <button class="chip" id="flt-pat-plan" onclick="setPatientFilter('Planifié')">Planifiés</button>
      </div>
      <div id="patients-list-container"></div>
    </section>

    <!-- TAB 7 : ANNUAIRE TÉLÉPHONIQUE COCHIN -->
    <section id="tab-annuaire" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
        <div>
          <div style="font-size:15px; font-weight:800; color:var(--text);">☎️ Annuaire Téléphonique — Hôpital Cochin</div>
          <div style="font-size:11px; color:var(--text-muted);">Radiologie B (Secrétariats, Consoles, DECT Chefs) • Orthopédie • Rhumatologie • Anapath • DAM</div>
        </div>
        <button class="chip active" style="flex-shrink:0; cursor:pointer; border:none;" onclick="openAddAnnuaireModal()">+ Numéro</button>
      </div>
      <div class="search-box">
        <span class="search-icon">⌕</span>
        <input type="text" class="search-input" id="annuaire-search" placeholder="Rechercher un nom, poste (ex: 12483), console, DECT, service..." oninput="renderAnnuaireTab()" />
      </div>
      <div class="chips-row" id="annuaire-cat-chips"></div>
      <div id="annuaire-list-container"></div>
    </section>

  </main>

  <!-- MODAL PATIENT -->
  <div class="modal-backdrop" id="patient-modal" onclick="if(event.target===this) closeModal()">
    <div class="modal-sheet">
      <div class="sheet-handle"></div>
      <div id="modal-body"></div>
    </div>
  </div>

  <!-- BOTTOM NAV DOCK (BARRE DES NOMBRES AU-DESSUS + 4 PAGES PRINCIPALES EN BAS) -->
  <div class="bottom-nav-wrap">
    <div class="kpi-strip">
      <div class="kpi-box" id="kpi-box-actes" onclick="openActiviteView('acte', 'upcoming')">
        <div class="kpi-val" style="color:var(--acte)" id="kpi-actes">-</div>
        <div class="kpi-lbl">Actes</div>
      </div>
      <div class="kpi-box" id="kpi-box-biopsies" onclick="openActiviteView('biopsie', 'upcoming')">
        <div class="kpi-val" style="color:var(--biopsie)" id="kpi-biopsies">-</div>
        <div class="kpi-lbl">Biopsies</div>
      </div>
      <div class="kpi-box" id="kpi-box-cs" onclick="openActiviteView('cs', 'upcoming')">
        <div class="kpi-val" style="color:var(--cs)" id="kpi-cs">-</div>
        <div class="kpi-lbl">Consult.</div>
      </div>
      <div class="kpi-box" id="kpi-box-avis-interv" onclick="switchTab('avis-interv')">
        <div class="kpi-val" style="color:var(--acte)" id="kpi-avis-interv">-</div>
        <div class="kpi-lbl">Avis RI</div>
      </div>
      <div class="kpi-box" id="kpi-box-avis-diag" onclick="switchTab('avis-diag')">
        <div class="kpi-val" style="color:var(--img)" id="kpi-avis-diag">-</div>
        <div class="kpi-lbl">Avis Diag</div>
      </div>
      <div class="kpi-box" id="kpi-box-perso" onclick="openPersoView('Non répondu')">
        <div class="kpi-val" style="color:var(--perso-msg)" id="kpi-perso">-</div>
        <div class="kpi-lbl">Mails</div>
      </div>
    </div>
    <nav class="bottom-nav">
      <button class="nav-item active" id="nav-agenda" onclick="switchTab('agenda')">
        <svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
        <span>Agenda</span>
      </button>
      <button class="nav-item" id="nav-suivi" onclick="openSuiviTab()">
        <svg viewBox="0 0 24 24"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
        <span>Suivi</span>
        <span class="nav-badge" id="badge-suivi-cnt" style="display:none;">0</span>
      </button>
      <button class="nav-item" id="nav-bloc" onclick="switchTab('bloc')">
        <svg viewBox="0 0 24 24"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 3h6v3H9z"/><path d="M8.5 11l2 2 4-4"/><line x1="8.5" y1="17" x2="15.5" y2="17"/></svg>
        <span>Bloc</span>
      </button>
      <button class="nav-item" id="nav-patients" onclick="switchTab('patients')">
        <svg viewBox="0 0 24 24"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
        <span>Dossiers</span>
      </button>
      <button class="nav-item" id="nav-annuaire" onclick="switchTab('annuaire')">
        <svg viewBox="0 0 24 24"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>
        <span>Annuaire</span>
      </button>
    </nav>
  </div>

  <script>
    const WEBHOOK_URL = "https://script.google.com/macros/s/AKfycbxLGqUevVWi36mNQ7WNoY2uhRsYLdsG_gQcscMPkP1GcQEt0LgdhGIuzYL2SM-uTcPq/exec";
    const SHEET_ID = "1qOnw1VC-77U7r4loUl7qdCIXWNW1zCFzE6iQnl52g5s";
    const GARDES_SHEET_ID = "1_XCqFLamiYM02RamAfc1khawt-jU3RG0CUU20x_M_Lw";
    // Le code d'accès est vérifié par le serveur (Apps Script) à chaque requête : rien de secret dans cette page.
    const STORAGE_PIN_KEY = "cochin_agenda_access_v2";
    try { localStorage.removeItem("cochin_agenda_pin_v1"); } catch (_) {}
    const STORAGE_CACHE_KEY = "cochin_agenda_cache_v8";
    const STORAGE_AVIS_KEY = "cochin_ri_avis_status_v1";

    const DEFAULT_GARDES_HIVER = __GARDES_JSON__;
    const GENERAL_PLANNING_NOV = __GENERAL_PLANNING_JSON__;
    // Congés de Thomas (conges_thomas.json) : priment sur toute vacation habituelle
    const CONGES_THOMAS = __CONGES_JSON__;
    const FERMETURES_POSTES = __FERMETURES_JSON__;
    // Postes « TL » du dernier planning d'Anne-Marie (sync_planning.py → my_planning_auto.json)
    const MY_PLANNING_AUTO = __MY_PLANNING_AUTO_JSON__;
    // Internes affectés à chaque poste (planning des internes, lecture seule)
    const INTERNES_BY_DAY = __INTERNES_BY_DAY_JSON__;
    function getCongeForIso(iso) {
      return (CONGES_THOMAS || []).find(c => iso >= c.start && iso <= c.end) || null;
    }
    const COCHIN_ANNUAIRE = __ANNUAIRE_JSON__;

    // Vacations personnelles Dr Thomas Lefevre (Planning Anne-Marie V3 + Vacations Clinique du Sport / JDP / GSH avec Catherine Deforge)
    const MY_VACATIONS = {
      "2026-11-02": { am: ["UCSA", "Staff RCP Méta OS"], pm: ["TDM Ollier 4 (SAU)"], note: "Prise de poste Cochin • RCP Méta-Os (DUBOIS O. & QUENTIN V.) • 15h IGEA • Marie 23h", offCochin: false },
      "2026-11-03": { am: ["TDM Achard 1"], pm: ["TDM Achard 1"], note: "4 gestes prévus (MARANDET 08h, DENIS 10h30, 3e à conf., CANTIN en fin de planning)", offCochin: false },
      "2026-11-04": { am: ["Gestes (C) (avec SL)"], pm: ["Consultation", "UCSA"], note: "", offCochin: false },
      "2026-11-05": { am: ["Journée libre Cochin"], pm: ["Journée libre Cochin"], note: "Jeudi libre (hors Cochin)", offCochin: true },
      "2026-11-06": { am: ["Écho (9h-12h / Yang)"], pm: ["IRM"], note: "", offCochin: false },
      "2026-11-09": { am: ["Consultation", "UCSA", "Staff RCP Méta OS"], pm: ["TDM Ollier 4 (SAU)", "IRM"], note: "", offCochin: false },
      "2026-11-10": { am: ["TDM Achard 1"], pm: ["TDM Achard 1"], note: "", offCochin: false },
      "2026-11-11": { am: ["FÉRIÉ (Armistice)"], pm: ["FÉRIÉ (Armistice)"], note: "Jour férié", offCochin: true },
      "2026-11-12": {
        am: ["Libéral : IRM Jardin des Plantes (JDP)"],
        pm: ["Libéral : Scanner Clinique Geoffroy St-Hilaire (GSH)"],
        note: "Clinique du Sport / JDP / GSH — Interlocuteur : Catherine Deforge",
        offCochin: true
      },
      "2026-11-13": { am: ["Écho (9h-12h / Yang)"], pm: ["Sans IRM (S2)"], note: "", offCochin: false },
      "2026-11-16": { am: ["Consultation", "UCSA", "Staff RCP Méta OS"], pm: ["Gestes (C)", "TDM Ollier 4 (SAU)"], note: "", offCochin: false },
      "2026-11-17": { am: ["TDM Achard 1 (AG dès 11h)"], pm: ["TDM Achard 1"], note: "Vacation AG à 11h • Marie garde", offCochin: false },
      "2026-11-18": { am: ["Gestes (C)"], pm: ["Consultation", "TDM Ollier 4 (SAU)", "UCSA"], note: "", offCochin: false },
      "2026-11-19": { am: ["Journée libre Cochin"], pm: ["Journée libre Cochin"], note: "09h30 RDV Visio MACSF (Tony TAHIRI) • Jeudi libre en journée • Garde de nuit Cochin", offCochin: true },
      "2026-11-20": { am: ["Écho (9h-12h / Yang)"], pm: ["IRM"], note: "", offCochin: false },
      "2026-11-23": { am: ["Consultation", "UCSA", "Staff RCP Méta OS"], pm: ["TDM Ollier 4 (SAU)", "TDM Ollier 3"], note: "", offCochin: false },
      "2026-11-24": { am: ["TDM Achard 1"], pm: ["TDM Achard 1"], note: "", offCochin: false },
      "2026-11-25": { am: ["Gestes (C)", "TDM Ollier 4 (SAU)"], pm: ["Consultation", "TDM Ollier 4 (SAU)"], note: "18h00 HEGP : Réunion PEC Méta Os (Point RI 20 min) + Dîner Coco Brasserie", offCochin: false },
      "2026-11-26": {
        am: ["Formation : Masterclass OsteoCool (Paris)"],
        pm: ["Formation : Masterclass OsteoCool (Paris)"],
        note: "Jeudi hors Cochin — Masterclass OsteoCool Medtronic",
        offCochin: true
      },
      "2026-11-27": { am: ["Écho (9h-12h / Yang)"], pm: ["Anapath (14h-16h)"], note: "", offCochin: false },
      "2026-11-30": { am: ["Consultation", "UCSA", "Staff RCP Méta OS"], pm: ["TDM Ollier 4 (SAU)", "TDM Ollier 3"], note: "", offCochin: false },
      "2026-12-01": { am: ["TDM Achard 1"], pm: ["TDM Achard 1"], note: "", offCochin: false },
      "2026-12-02": { am: ["Gestes (C)", "TDM Ollier 4 (SAU)"], pm: ["Gestes (C)", "TDM Ollier 4 (SAU)"], note: "Mer. 02/12 PM : Poste C (remplacement Pr J-L. Drapé — cours DIU MSK) + TDM Ollier 4 (SAU) • Confirmé par Anne-Marie Fortin", offCochin: false },
      "2026-12-03": { am: ["Journée libre Cochin"], pm: ["Journée libre Cochin"], note: "Jeudi hors Cochin — Masterclass Cryo MSK (Valence, Jour 1)", offCochin: true },
      "2026-12-04": { am: ["Écho (9h-12h / Yang)"], pm: ["IRM"], note: "Masterclass Cryo MSK (Valence, Jour 2)", offCochin: false },
      "2026-12-09": { am: ["Gestes (C)", "TDM Ollier 4 (SAU)"], pm: ["TDM Achard 1 (rempl. Seror)", "Consultation", "UCSA"], note: "Mer. 09/12 PM : TDM Achard 1 en remplacement de Martin Seror (obsèques) — confirmé à Anne-Marie Fortin", offCochin: false, manual: true },
      "2026-12-11": { am: ["Écho (9h-12h / Yang)"], pm: ["TDM Achard 1 (dès 14h — suppl. S. Lusi)"], note: "Ven. 11/12 PM : suppléance Dr Stefano Lusi dès 14h pour la 2e biopsie au Scanner Achard (DU Hanche 14h45–15h15, pas d'IRM) — confirmé à Anne-Marie Fortin", offCochin: false, manual: true },
      "2026-12-12": {
        am: ["Formation : 20e J.A.E Écho Locomoteur (SIMS)"],
        pm: ["Formation : 20e J.A.E Écho Locomoteur (SIMS)"],
        note: "Samedi 12/12 (08h30–17h30) — Salons de l'Aveyron, Paris 12e",
        offCochin: true
      },
      "2026-12-28": { am: ["Congés de fin d'année"], pm: ["Congés de fin d'année"], note: "Congés de fin d'année (28/12 – 03/01) • Validé par Anne-Marie Fortin", offCochin: true },
      "2026-12-29": { am: ["Congés de fin d'année"], pm: ["Congés de fin d'année"], note: "Congés de fin d'année (28/12 – 03/01) • Validé par Anne-Marie Fortin", offCochin: true },
      "2026-12-30": { am: ["Congés de fin d'année"], pm: ["Congés de fin d'année"], note: "Congés de fin d'année (28/12 – 03/01) • Validé par Anne-Marie Fortin", offCochin: true },
      "2026-12-31": { am: ["Congés de fin d'année"], pm: ["Congés de fin d'année"], note: "Congés de fin d'année (28/12 – 03/01) • Validé par Anne-Marie Fortin", offCochin: true },
      "2027-01-01": { am: ["FÉRIÉ (Jour de l'An)"], pm: ["FÉRIÉ (Jour de l'An)"], note: "Congés de fin d'année (28/12 – 03/01)", offCochin: true },
      "2027-01-18": { am: ["Formation : Workshop Morton (Marseille)"], pm: ["Formation : Workshop Morton (Marseille)"], note: "Workshop Morton chez le Pr Le Corroller (Marseille) • Absence validée par Anne-Marie Fortin (25/11)", offCochin: true, manual: true },
      "2027-01-19": { am: ["Formation : Workshop Morton (Marseille)"], pm: ["Formation : Workshop Morton (Marseille)"], note: "Workshop Morton chez le Pr Le Corroller (Marseille) • Absence validée par Anne-Marie Fortin (25/11)", offCochin: true, manual: true },
      "2027-05-26": { am: ["Gestes (C)", "TDM Ollier 4 (SAU)"], pm: ["Congrès : RISE 2027 (Paris 13e dès 13h30 + dîner)"], note: "Congrès RISE 2027 (1ère éd. FRI — Jour 1 dès 13h30 Paris 13e + dîner/soirée offert) • Invitation Dr M-P. Talabard (10/12/2026)", offCochin: false, manual: true },
      "2027-05-27": { am: ["Congrès : RISE 2027 (Amphi Cochin — Topo 12h00)"], pm: ["Congrès : RISE 2027 (Amphi Cochin)"], note: "Congrès RISE 2027 (08h30–18h00, Amphi Cochin) • Topo TL 12h00–12h15 : Radiofréquence du rachis (15 min Q&A inclus)", offCochin: true, manual: true },
      "2027-09-17": { am: ["Formation : Masterclass IA"], pm: ["Formation : Masterclass IA"], note: "Masterclass IA — date à bloquer (WhatsApp Dr M-P. Talabard 01/12/2026)", offCochin: true, manual: true }
    };

    const MAQUETTE_DEFAULT_DOW = {
      1: { am: ["Consultation", "UCSA", "Staff RCP Méta OS"], pm: ["Gestes (C)", "TDM Ollier 4 (SAU)"], short: "CS/Gestes", color: "post-cs", offCochin: false },
      2: { am: ["TDM Achard 1"], pm: ["TDM Achard 1"], short: "TDM Ach.1", color: "post-tdm-achard", offCochin: false },
      3: { am: ["Gestes (C)"], pm: ["Consultation", "TDM Ollier 4 (SAU)"], short: "Gestes/CS", color: "post-gestes", offCochin: false },
      4: { am: ["Journée libre Cochin"], pm: ["Journée libre Cochin"], short: "Libre", color: "post-libre", offCochin: true },
      5: { am: ["Écho (9h-12h)"], pm: ["IRM (1 sem/2)"], short: "Écho/IRM", color: "post-echo", offCochin: false }
    };

    // RDV & événements personnels : chargés depuis l'API authentifiée (jamais écrits dans cette page publique).
    // Mise à jour : éditer personal_data.json puis `python3 sync_sheet.py --push-personal`.
    let PERSONAL_MAIL_RDVS = [];

    let DEFAULT_QUESTIONS_PERSO = []; // chargé depuis l'API authentifiée (voir personal_data.json)

    let enteredPin = "";
    let currentTab = "agenda";
    let calendarView = "day";
    let agendaScope = "mine"; // 'mine' (Mon agenda) | 'all' (Agenda général)

    const _initNow = new Date();
    let selectedDate = new Date(_initNow.getFullYear(), _initNow.getMonth(), _initNow.getDate(), 12, 0, 0);
    // Jour réel lors du dernier affichage : si l'app (PWA iOS) reste ouverte en arrière-plan
    // et qu'on la rouvre un autre jour, on revient automatiquement sur aujourd'hui.
    let _lastSeenTodayIso = dateToIso(_initNow);
    function rollSelectedDateIfNewDay() {
      const now = new Date();
      const todayIso = dateToIso(now);
      if (todayIso === _lastSeenTodayIso) return false;
      _lastSeenTodayIso = todayIso;
      selectedDate = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 12, 0, 0);
      try { renderCalendar({ scrollStrip: true, alignMonday: true }); } catch (_) {}
      try { updateKpis(); } catch (_) {}
      return true;
    }
    setInterval(() => { if (document.visibilityState === "visible") rollSelectedDateIfNewDay(); }, 60000);

    let actesFilter = "all";
    let avisFilter = "all";
    let avisCategoryFilter = "all"; // 'all' | 'interventionnel' | 'diagnostic'
    const STORAGE_AVIS_SORT_KEY = "cochin_ri_avis_sort_v1";
    let avisSortOrder = (() => {
      try {
        const s = localStorage.getItem("cochin_ri_avis_sort_v1");
        return s === "asc" ? "asc" : "desc";
      } catch (_) {
        return "desc";
      }
    })();
    let persoFilter = "Non répondu";
    let csFilter = "all";
    let patientFilter = "all";

    const INITIAL_SHEET_DATA = __INITIAL_SHEET_DATA_JSON__;

    let appData = {
      Data: INITIAL_SHEET_DATA.Data || [],
      Demandes_avis: INITIAL_SHEET_DATA.Demandes_avis || [],
      Questions_perso: DEFAULT_QUESTIONS_PERSO,
      Consultations: INITIAL_SHEET_DATA.Consultations || [],
      Imagerie_Anesthesie: INITIAL_SHEET_DATA.Imagerie_Anesthesie || [],
      Biopsies: INITIAL_SHEET_DATA.Biopsies || [],
      actes: INITIAL_SHEET_DATA.actes || [],
      gardes: DEFAULT_GARDES_HIVER
    };

    // Le code d'accès est vérifié uniquement par le serveur (aucune empreinte publiée dans la page).

    function normalizeAccessCodeClient(code) {
      return String(code || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
    }

    function onPinInputChange(inpEl) {
      if (!inpEl) return;
      const errEl = document.getElementById("lock-error");
      if (errEl && errEl.textContent) errEl.textContent = "";
    }

    function submitPinForm(ev) {
      if (ev) ev.preventDefault();
      const inpEl = document.getElementById("pin-kbd-input");
      const val = inpEl ? String(inpEl.value || "").trim() : "";
      verifyPinAndLoad(val);
    }

    // Si l'écran de verrouillage est affiché et qu'on tape un caractère au clavier sans avoir cliqué dans le champ, le saisir directement
    window.addEventListener("keydown", (e) => {
      const lock = document.getElementById("lock-screen");
      if (!lock || lock.classList.contains("hidden")) return;
      const inp = document.getElementById("pin-kbd-input");
      if (!inp || document.activeElement === inp) return;
      if (/^[0-9a-zA-Z]$/.test(e.key)) {
        inp.focus();
      }
    });


    async function sha256HexBrowser(str) {
      const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(str || "")));
      return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, "0")).join("");
    }

    async function verifyPinAndLoad(pin) {
      const errEl = document.getElementById("lock-error");
      const inpEl = document.getElementById("pin-kbd-input");
      const code = String(pin || "").trim();
      const norm = normalizeAccessCodeClient(code);
      if (norm.length < 6) {
        if (errEl) errEl.textContent = "Veuillez saisir votre code d'accès.";
        return;
      }
      if (errEl) errEl.textContent = "Vérification…";
      let pingOk = false, offline = false;
      try {
        const pong = await callApi("ping", {}, norm);
        pingOk = !!(pong && pong.status === "ok" && pong.role);
      } catch (_) { offline = true; }
      if (!pingOk) {
        if (errEl) errEl.textContent = offline ? "Connexion impossible : vérifiez le réseau puis réessayez." : "Code d'accès incorrect.";
        if (inpEl) {
          inpEl.value = "";
          inpEl.focus();
        }
        return;
      }
      if (errEl) errEl.textContent = "";
      if (inpEl) inpEl.value = "";
      localStorage.setItem(STORAGE_PIN_KEY, norm);
      document.getElementById("lock-screen").classList.add("hidden");
      updateKpis();
      renderCurrentTab();
      syncFromCloud(true);
    }

    // Verrouille l'app et efface les données locales (code révoqué / invalide).
    function lockApp(msg) {
      try {
        localStorage.removeItem(STORAGE_PIN_KEY);
        localStorage.removeItem(STORAGE_CACHE_KEY);
      } catch (_) {}
      const lock = document.getElementById("lock-screen");
      if (lock) lock.classList.remove("hidden");
      const errEl = document.getElementById("lock-error");
      if (errEl && msg) errEl.textContent = msg;
    }

    // Neutralise les balises HTML dans toutes les données distantes (anti-XSS : les rendus utilisent innerHTML).
    function sanitizeDeep(v, depth) {
      depth = depth || 0;
      if (depth > 10) return v;
      if (typeof v === "string") return v.replace(/</g, "＜").replace(/>/g, "＞");
      if (Array.isArray(v)) return v.map(x => sanitizeDeep(x, depth + 1));
      if (v && typeof v === "object") {
        const o = {};
        for (const k of Object.keys(v)) {
          if (k === "__proto__" || k === "constructor" || k === "prototype") continue;
          o[sanitizeDeep(k, depth + 1)] = sanitizeDeep(v[k], depth + 1);
        }
        return o;
      }
      return v;
    }


    function buildLegacyPayload(action, params) {
      const k = ["eval", "code"].join("_");
      if (action === "read_all") {
        return { [k]: `
          function readTab(name, defaultHeaderRow) {
            var sh = ss.getSheetByName(name);
            if (!sh) return [];
            var vals = sh.getDataRange().getDisplayValues();
            if (vals.length < 7) return [];
            var headerRow = defaultHeaderRow;
            for (var r = 6; r <= 8 && r < vals.length; r++) {
              var rowStr = vals[r].join(' ').toLowerCase();
              if (rowStr.indexOf('identité patient') !== -1 || rowStr.indexOf('identite patient') !== -1) {
                headerRow = r + 1;
                break;
              }
            }
            if (vals.length <= headerRow) return [];
            var headers = vals[headerRow - 1];
            var out = [];
            for (var i = headerRow; i < vals.length; i++) {
              var row = vals[i];
              var empty = true;
              for (var m = 0; m < row.length; m++) {
                if (String(row[m]).trim() !== '') { empty = false; break; }
              }
              if (empty) continue;
              var obj = { _row: i + 1 };
              for (var c = 0; c < headers.length; c++) {
                var h = String(headers[c]).trim();
                if (h) obj[h] = row[c];
              }
              var patName = String(obj['Identité Patient'] || '').trim();
              if (!patName) continue;
              out.push(obj);
            }
            return out;
          }
          var gardesMap = {};
          try {
            var gss = SpreadsheetApp.openById('${GARDES_SHEET_ID}');
            var gsh = gss.getSheets()[0];
            var gvals = gsh.getDataRange().getValues();
            var gdisp = gsh.getDataRange().getDisplayValues();
            for (var r = 1; r < gvals.length; r++) {
              var cell = gvals[r][1];
              if (cell instanceof Date) {
                var iso = cell.getFullYear() + '-' + ('0' + (cell.getMonth() + 1)).slice(-2) + '-' + ('0' + cell.getDate()).slice(-2);
                var noms = [];
                for (var col = 3; col <= 7; col++) {
                  var v = String(gdisp[r][col] || '').trim();
                  if (v) noms.push(v);
                }
                var is_tl = false;
                for (var n = 0; n < noms.length; n++) {
                  if (noms[n].toUpperCase().indexOf('LEFEVRE') !== -1) is_tl = true;
                }
                gardesMap[iso] = { nature: gdisp[r][2] || '', noms: noms, is_tl: is_tl };
              }
            }
          } catch (err) {}
          var persoStatus = {}, suiviProp = {}, pRdvs = [], pQs = [], pCrs = {};
          try {
            var props = PropertiesService.getScriptProperties();
            function getBig(key, fallback) { return getBigProperty_(key, fallback); }
            var pRaw = props.getProperty('cochin_perso_status_v4');
            if (pRaw) persoStatus = JSON.parse(pRaw);
            var sRaw = props.getProperty('cochin_suivi_bloc_v1');
            if (sRaw) suiviProp = JSON.parse(sRaw);
            pRdvs = getBig('cochin_personal_rdvs_v1', []);
            pQs = getBig('cochin_questions_perso_v1', []);
            pCrs = getBig('cochin_patient_crs_v1', {});
          } catch (err2) {}
          var avInterv = readTab('Avis Interventionnel', 8).map(function(x) {
            x["Catégorie d'avis"] = 'Avis Interventionnel';
            x._sheet = 'Avis Interventionnel';
            return x;
          });
          var avDiag = readTab('Avis Diagnostic', 8).map(function(x, idx) {
            x["Catégorie d'avis"] = 'Avis Diagnostic';
            x._sheet = 'Avis Diagnostic';
            x._sheetRow = x._row;
            x._row = 1000 + Number(x._row || idx);
            return x;
          });
          var avAll = (avInterv.length || avDiag.length) ? avInterv.concat(avDiag) : readTab("Demandes d'avis", 8);
          return {
            Data: readTab('Data', 7),
            Avis_Interventionnel: avInterv,
            Avis_Diagnostic: avDiag,
            Demandes_avis: avAll,
            Consultations: readTab('Consultations', 8),
            Imagerie_Anesthesie: readTab('Imagerie & Anesthésie', 8),
            Biopsies: readTab('Biopsies', 8),
            actes: readTab('actes', 8),
            gardes: gardesMap,
            perso_status: persoStatus,
            suivi_bloc: suiviProp,
            personal_rdvs: pRdvs,
            questions_perso: pQs,
            patient_crs: pCrs
          };
        ` };
      }
      if (action === "save_suivi" && params && params.entry) {
        const entry = params.entry;
        const safePat = JSON.stringify(entry.patient_name || "");
        const safeIpp = JSON.stringify(String(entry.ipp || "").replace(/[^0-9]/g, ""));
        const safeMat = JSON.stringify(entry.materiel || "");
        const safeRem = JSON.stringify(entry.remarques || "");
        const safeAna = JSON.stringify(entry.anapath || "");
        const safeSuiviCs = JSON.stringify(entry.suivi_cs || "");
        const safeEntryJson = JSON.stringify(entry);
        const rowHint = Number(entry.row || 0);
        const cat = String(entry.category || "");
        return { [k]: `
          var patTarget = ${safePat}.toLowerCase().replace(/[^a-z0-9]/g, '');
          var ippTarget = ${safeIpp};
          function findRowInSheet(sh, hintRow) {
            if (!sh) return 0;
            var lastRow = sh.getLastRow();
            if (hintRow >= 9 && hintRow <= lastRow) {
              var hPat = String(sh.getRange(hintRow, 4).getDisplayValue() || '').toLowerCase().replace(/[^a-z0-9]/g, '');
              if (hPat && patTarget && (hPat.indexOf(patTarget) !== -1 || patTarget.indexOf(hPat) !== -1)) return hintRow;
            }
            if (lastRow >= 9) {
              var vals = sh.getRange(9, 2, lastRow - 8, 4).getDisplayValues();
              for (var i = 0; i < vals.length; i++) {
                var rPat = String(vals[i][2] || '').toLowerCase().replace(/[^a-z0-9]/g, '');
                var rIpp = String(vals[i][3] || '').replace(/[^0-9]/g, '');
                if ((ippTarget && ippTarget.length >= 7 && rIpp === ippTarget) || (rPat && patTarget && (rPat === patTarget || rPat.indexOf(patTarget) !== -1 || patTarget.indexOf(rPat) !== -1))) return 9 + i;
              }
            }
            return 0;
          }
          var updated = [];
          var shBio = ss.getSheetByName('Biopsies');
          var rBio = findRowInSheet(shBio, '${cat}' === 'biopsie' ? ${rowHint} : 0);
          if (rBio >= 9) { shBio.getRange(rBio, 11, 1, 4).setValues([[${safeMat}, ${safeRem}, ${safeAna}, ${safeSuiviCs}]]); updated.push('Biopsies:' + rBio); }
          var shAct = ss.getSheetByName('actes');
          var rAct = findRowInSheet(shAct, '${cat}' === 'acte' ? ${rowHint} : 0);
          if (rAct >= 9) { shAct.getRange(rAct, 11, 1, 3).setValues([[${safeMat}, ${safeRem}, ${safeSuiviCs}]]); updated.push('actes:' + rAct); }
          var shCs = ss.getSheetByName('Consultations');
          var rCs = findRowInSheet(shCs, '${cat}' === 'cs' ? ${rowHint} : 0);
          if (rCs >= 9) { shCs.getRange(rCs, 11).setValue(${safeSuiviCs}); updated.push('Consultations:' + rCs); }
          try {
            var props = PropertiesService.getScriptProperties();
            var cur = JSON.parse(props.getProperty('cochin_suivi_bloc_v1') || '{}');
            var ent = ${safeEntryJson};
            cur[ent.suivi_key] = ent;
            props.setProperty('cochin_suivi_bloc_v1', JSON.stringify(cur));
          } catch (e2) {}
          return { updated: updated };
        ` };
      }
      if (action === "set_avis_status" && params) {
        const safeStatus = params.status === "Répondu" ? "Répondu" : "Non répondu";
        const safeRep = JSON.stringify(params.repondant || "");
        const safePatNorm = JSON.stringify(params.pat_norm || "");
        return { [k]: `
          var pNormSync = ${safePatNorm};
          var updated = [];
          var subTabs = ["Avis Interventionnel", "Avis Diagnostic", "Demandes d'avis"];
          for (var stIdx = 0; stIdx < subTabs.length; stIdx++) {
            var subSh = ss.getSheetByName(subTabs[stIdx]);
            if (subSh && subSh.getLastRow() >= 9) {
              var subPats = subSh.getRange(9, 4, subSh.getLastRow() - 8, 1).getDisplayValues();
              for (var sRow = 0; sRow < subPats.length; sRow++) {
                var sp = String(subPats[sRow][0] || '').toLowerCase().replace(/[^a-z0-9]/g, '');
                if (pNormSync && sp && (sp.indexOf(pNormSync) !== -1 || pNormSync.indexOf(sp) !== -1)) {
                  var rNum = 9 + sRow;
                  subSh.getRange(rNum, 7).setValue('${safeStatus}');
                  var cRep = subSh.getRange(rNum, 8).getDisplayValue();
                  if (!cRep || cRep.indexOf('En attente') !== -1 || cRep === 'Non spécifié' || cRep === '-') {
                    subSh.getRange(rNum, 8).setValue(${safeRep});
                  }
                  updated.push(subTabs[stIdx] + ':' + rNum);
                  break;
                }
              }
            }
          }
          return { updated: updated, newStatus: '${safeStatus}' };
        ` };
      }
      if (action === "set_perso_status" && params && params.patch) {
        const safePatch = JSON.stringify(params.patch);
        return { [k]: `
          var props = PropertiesService.getScriptProperties();
          var cur = {};
          try { cur = JSON.parse(props.getProperty('cochin_perso_status_v4') || '{}'); } catch (e) {}
          var patch = ${safePatch};
          for (var m in patch) cur[m] = patch[m];
          props.setProperty('cochin_perso_status_v4', JSON.stringify(cur));
          return { ok: true };
        ` };
      }
      return null;
    }

    // Appel authentifié à l'API Apps Script (compatible avec le déploiement actuel et la nouvelle version).
    async function callApi(action, params, tokenOverride) {
      const token = tokenOverride || localStorage.getItem(STORAGE_PIN_KEY) || "";
      if (!token) throw new Error("Non authentifié");
      const norm = normalizeAccessCodeClient(token);
      const resp = await fetch(WEBHOOK_URL, {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify(Object.assign({}, params || {}, { action: action, token: norm })),
        redirect: "follow"
      });
      if (!resp.ok) throw new Error("Webhook HTTP " + resp.status);
      const json = await resp.json();
      if (json && json.status === "unauthorized" && !tokenOverride) {
        lockApp("Code d'accès refusé : saisissez-le à nouveau.");
        return json;
      }
      if (json && json.counts && json.evalResult === undefined && json.result === undefined) {
        const legacyBody = buildLegacyPayload(action, params);
        if (legacyBody) {
          const resp2 = await fetch(WEBHOOK_URL, {
            method: "POST",
            headers: { "Content-Type": "text/plain;charset=utf-8" },
            body: JSON.stringify(legacyBody),
            redirect: "follow"
          });
          if (resp2.ok) return await resp2.json();
        }
      }
      return json;
    }

    let isSyncingNow = false;
    async function syncFromCloud(showIndicator) {
      rollSelectedDateIfNewDay();
      const savedPin = localStorage.getItem(STORAGE_PIN_KEY);
      if (!savedPin || isSyncingNow) return;
      isSyncingNow = true;
      const btnArrow = document.getElementById("btn-sync-arrow");
      const ptrEl = document.getElementById("ptr-indicator");
      const ptrSvg = document.getElementById("ptr-svg");
      const startTs = Date.now();
      if (showIndicator) {
        if (btnArrow) btnArrow.classList.add("spinning");
        if (ptrEl) {
          ptrEl.classList.remove("pulling");
          ptrEl.classList.add("refreshing");
          ptrEl.style.opacity = "1";
          ptrEl.style.transform = "translate(-50%, 6px)";
        }
        if (ptrSvg) ptrSvg.style.transform = "";
      }
      try {
        const CURRENT_BUILD_ID = "v95"; /*__APP_BUILD_ID:v95__*/
        // 1. Vérifier en parallèle si une nouvelle version de l'app est publiée (sans cache)
        const htmlRefreshPromise = fetch("./index.html?_t=" + Date.now(), { cache: "no-store" })
          .then(r => r.ok ? r.text() : null)
          .then(async htmlTxt => {
            if (!htmlTxt) return;
            const buildMatch = htmlTxt.match(/\\/\\*__APP_BUILD_ID:(v\\d+)__\\*\\//);
            if (buildMatch && buildMatch[1] && buildMatch[1] !== CURRENT_BUILD_ID) {
              if ("caches" in window) {
                try {
                  const keys = await caches.keys();
                  await Promise.all(keys.map(k => caches.delete(k)));
                } catch (_) {}
              }
              window.location.reload();
              return;
            }
          })
          .catch(() => {});

        if ("serviceWorker" in navigator) {
          navigator.serviceWorker.getRegistration().then(reg => { if (reg) reg.update().catch(() => {}); }).catch(() => {});
        }

        // 2. Récupérer en direct les 6 onglets médicaux du Google Sheet + Gardes + Statuts Mails via Apps Script Webhook
        const [wRes] = await Promise.all([
          callApi("read_all").catch(() => null),
          htmlRefreshPromise
        ]);

        if (wRes && wRes.status === "ok" && wRes.evalResult) {
          const syncedAt = new Date().toISOString();
          const cachePayload = { ok: true, synced_at: syncedAt, data: wRes.evalResult };
          localStorage.setItem(STORAGE_CACHE_KEY, JSON.stringify(cachePayload));
          applySheetData(wRes.evalResult, syncedAt);
        } else {
          appData.Questions_perso = loadPersoWithLocalStatus(null);
          appData.Demandes_avis = applyLocalAvisStatus(appData.Demandes_avis);
          updateKpis();
          renderCurrentTab();
        }
      } catch (e) {
        appData.Questions_perso = loadPersoWithLocalStatus(null);
        appData.Demandes_avis = applyLocalAvisStatus(appData.Demandes_avis);
        updateKpis();
        renderCurrentTab();
      } finally {
        const elapsed = Date.now() - startTs;
        const waitMore = showIndicator ? Math.max(0, 450 - elapsed) : 0;
        setTimeout(() => {
          if (btnArrow) btnArrow.classList.remove("spinning");
          if (ptrEl) {
            ptrEl.classList.remove("refreshing");
            ptrEl.style.opacity = "0";
            ptrEl.style.transform = "translate(-50%, -70px)";
          }
          isSyncingNow = false;
        }, waitMore);
      }
    }

    function initPullToRefresh() {
      let startY = 0;
      let startX = 0;
      let pulling = false;
      let pullDist = 0;
      const ptrEl = document.getElementById("ptr-indicator");
      const ptrSvg = document.getElementById("ptr-svg");

      document.addEventListener("touchstart", (e) => {
        if (isSyncingNow) return;
        if (window.scrollY > 2) return;
        const modal = document.getElementById("patient-modal");
        if (modal && modal.classList.contains("open")) return;
        const lock = document.getElementById("lock-screen");
        if (lock && !lock.classList.contains("hidden")) return;
        startY = e.touches[0].clientY;
        startX = e.touches[0].clientX;
        pulling = true;
        pullDist = 0;
      }, { passive: true });

      document.addEventListener("touchmove", (e) => {
        if (!pulling || isSyncingNow) return;
        const dy = e.touches[0].clientY - startY;
        const dx = e.touches[0].clientX - startX;
        if (dy <= 0 || Math.abs(dx) > dy * 0.85 || window.scrollY > 2) {
          if (pullDist > 0 && ptrEl) {
            ptrEl.classList.remove("pulling");
            ptrEl.style.opacity = "0";
            ptrEl.style.transform = "translate(-50%, -70px)";
          }
          pulling = false;
          pullDist = 0;
          return;
        }
        pullDist = Math.min(dy * 0.48, 68);
        if (pullDist > 6 && ptrEl && ptrSvg) {
          ptrEl.classList.add("pulling");
          const progress = Math.min(1, pullDist / 48);
          ptrEl.style.opacity = String(progress);
          ptrEl.style.transform = `translate(-50%, ${pullDist - 56}px)`;
          ptrSvg.style.transform = `rotate(${pullDist * 4.5}deg)`;
        }
      }, { passive: true });

      document.addEventListener("touchend", () => {
        if (!pulling || isSyncingNow) return;
        pulling = false;
        if (pullDist >= 48) {
          syncFromCloud(true);
        } else if (ptrEl) {
          ptrEl.classList.remove("pulling");
          ptrEl.style.opacity = "0";
          ptrEl.style.transform = "translate(-50%, -70px)";
        }
        pullDist = 0;
      }, { passive: true });

      // Garantir le défilement vertical et horizontal à la molette de souris sur tous les navigateurs / WebViews
      window.addEventListener("wheel", (e) => {
        if (e.ctrlKey || e.metaKey) return;
        const dy = e.deltaY || 0;
        const dx = e.deltaX || 0;
        if (!dy && !dx) return;

        // 1. Si la modale patient est ouverte, défiler l'intérieur de la modale
        const modal = document.getElementById("patient-modal");
        if (modal && modal.classList.contains("open")) {
          const sheet = modal.querySelector(".modal-sheet");
          if (sheet && dy) {
            const before = sheet.scrollTop;
            requestAnimationFrame(() => {
              if (sheet.scrollTop === before) sheet.scrollTop += dy;
            });
          }
          return;
        }

        // 2. Si le curseur survole une barre horizontale (barre des jours, semaines, gardes, filtres), la molette fait défiler la barre horizontalement
        const horiz = e.target && e.target.closest
          ? e.target.closest("#day-strip-scroll, #weeks-selector-scroll, .garde-strip, .chips-row")
          : null;
        if (horiz && horiz.scrollWidth > horiz.clientWidth && Math.abs(dy) > Math.abs(dx)) {
          horiz.scrollLeft += dy;
          if (horiz.id === "day-strip-scroll") updateDayStripVisibleMonth();
          e.preventDefault();
          return;
        }

        // 3. Défilement vertical de la page
        if (dy) {
          const scEl = document.scrollingElement || document.documentElement;
          const beforeY = window.scrollY || scEl.scrollTop || 0;
          requestAnimationFrame(() => {
            const afterY = window.scrollY || scEl.scrollTop || 0;
            if (afterY === beforeY) {
              scEl.scrollTop += dy;
              if ((window.scrollY || scEl.scrollTop || 0) === beforeY) {
                document.body.scrollTop += dy;
              }
            }
          });
        }
      }, { passive: false });
    }

    const STORAGE_PERSO_KEY = "cochin_ri_perso_status_v3";
    const STORAGE_SUIVI_KEY = "cochin_ri_suivi_bloc_v1";
    let suiviFilter = "done";
    let suiviBlocMap = {};

    // Renvois courts écrits dans le Google Sheet à la place d'un CR dicté complet
    // (« CR CS 30/11 dicté · voir app / Comptes_Rendus », « CR CS 16/11 validé · voir onglet Comptes_Rendus »).
    // Ils ne doivent jamais écraser le vrai CR dicté ni s'injecter comme annotation clinique dans un CR.
    function isSheetSuiviPlaceholderLine(line) {
      const s = String(line || "").trim();
      if (!s) return false;
      return /^(?:CR\\s+(?:CS|consultation)\\b[^\\n]*(?:voir\\s+(?:app|onglet)|Comptes[_ ]Rendus)|voir\\s+app\\s*\\/\\s*Comptes[_ ]Rendus)/i.test(s);
    }

    function stripSheetSuiviPlaceholders(txt) {
      return String(txt || "")
        .split(/\\r?\\n/)
        .filter(line => !isSheetSuiviPlaceholderLine(line))
        .join("\\n")
        .replace(/^\\n+|\\n+$/g, "")
        .trim();
    }

    function loadSuiviBlocMap(cloudSuivi) {
      let localMap = {};
      try {
        localMap = JSON.parse(localStorage.getItem(STORAGE_SUIVI_KEY) || "{}");
      } catch (e) {}
      for (const k of Object.keys(localMap)) {
        if (localMap[k] && typeof localMap[k].suivi_cs === "string") {
          const cleaned = stripSheetSuiviPlaceholders(localMap[k].suivi_cs);
          if (cleaned !== localMap[k].suivi_cs) {
            localMap[k] = Object.assign({}, localMap[k], { suivi_cs: cleaned });
          }
        }
      }
      if (cloudSuivi && typeof cloudSuivi === "object") {
        suiviBlocMap = Object.assign({}, cloudSuivi, localMap);
        for (const k of Object.keys(cloudSuivi)) {
          const cloudCleanCs = stripSheetSuiviPlaceholders(cloudSuivi[k] && cloudSuivi[k].suivi_cs);
          const cloudEntry = cloudSuivi[k] ? Object.assign({}, cloudSuivi[k], { suivi_cs: cloudCleanCs }) : cloudSuivi[k];
          const tCloud = Date.parse((cloudEntry && cloudEntry.updated_at) || "") || 0;
          const tLocal = Date.parse((localMap[k] && localMap[k].updated_at) || "") || 0;
          if (cloudEntry && (!localMap[k] || (tCloud && (!tLocal || tCloud >= tLocal)))) {
            suiviBlocMap[k] = cloudEntry;
          } else if (cloudEntry && suiviBlocMap[k]) {
            // Copie locale plus récente : on garde ses notes, mais on y ajoute les CR dictés déposés
            // par le Mac mini (« — CR de consultation dicté … — ») qu'elle n'a pas encore (30/11 : CR Pavlovic invisible).
            const cloudCs = String(cloudEntry.suivi_cs || "");
            let localCs = stripSheetSuiviPlaceholders(suiviBlocMap[k].suivi_cs || "");
            const blocs = cloudCs.split(/(?=— CR de consultation dicté)/).filter(b => b.startsWith("— CR de consultation dicté"));
            const manquants = blocs.filter(b => !localCs.includes(b.split("\\n")[0]));
            if (manquants.length) {
              localCs = (localCs.trim() ? localCs.trim() + "\\n\\n" : "") + manquants.map(b => b.trim()).join("\\n\\n");
              suiviBlocMap[k] = Object.assign({}, suiviBlocMap[k], { suivi_cs: localCs });
            } else if (localCs !== String(suiviBlocMap[k].suivi_cs || "")) {
              suiviBlocMap[k] = Object.assign({}, suiviBlocMap[k], { suivi_cs: localCs });
            }
          }
          // Le marqueur « CR validé » vient toujours du serveur, même si la copie locale est plus récente.
          if (cloudEntry && cloudEntry.cr_valide && suiviBlocMap[k] && !suiviBlocMap[k].cr_valide) {
            suiviBlocMap[k] = Object.assign({}, suiviBlocMap[k], { cr_valide: cloudEntry.cr_valide });
          }
        }
        try {
          localStorage.setItem(STORAGE_SUIVI_KEY, JSON.stringify(suiviBlocMap));
        } catch (e) {}
      } else {
        suiviBlocMap = localMap;
      }
      return suiviBlocMap;
    }

    function getSuiviKey(ev) {
      return `${ev.isoDate || "nodate"}_${normName(ev.patient)}_${ev.category || "acte"}`;
    }

    function getSuiviEntry(ev) {
      const k = getSuiviKey(ev);
      const fallbackKey = `${ev.isoDate || "nodate"}_${normName(ev.patient)}`;
      const patNorm = normName(ev.patient);
      const stored = suiviBlocMap[k] || suiviBlocMap[fallbackKey] || {};
      const storedSuiviCs = stripSheetSuiviPlaceholders(stored.suivi_cs || "");

      let patMat = ev.sheetMateriel || "";
      let patRem = ev.sheetRemarquesSuivi || "";
      let patAna = ev.sheetAnapath || "";
      let patSuiviCs = stripSheetSuiviPlaceholders(ev.sheetSuiviCs || "");

      if (patNorm) {
        // Priorité à suiviBlocMap (contient les CR de consultation dictés complets) avant les colonnes courtes du Sheet
        const patEntries = Object.values(suiviBlocMap)
          .filter(v => v && (normName(v.patient_name) === patNorm || String(v.suivi_key || "").split("_")[1] === patNorm))
          .sort((x, y) => String(y.updated_at || "").localeCompare(String(x.updated_at || "")));
        for (const val of patEntries) {
          if (!patMat && val.materiel) patMat = val.materiel;
          if (!patRem && val.remarques) patRem = val.remarques;
          if (!patAna && val.anapath) patAna = val.anapath;
          const vScs = stripSheetSuiviPlaceholders(val.suivi_cs || "");
          if (vScs && (!patSuiviCs || (/—\\s*CR de consultation dicté/i.test(vScs) && !/—\\s*CR de consultation dicté/i.test(patSuiviCs)))) {
            patSuiviCs = vScs;
          }
        }
        for (const b of (appData.Biopsies || [])) {
          if (normName(b["Identité Patient"]) === patNorm) {
            if (!patMat && b["Matériel utilisé"]) patMat = b["Matériel utilisé"];
            if (!patRem && (b["Remarques (Bloc)"] || b["Remarques & Suivi"])) patRem = b["Remarques (Bloc)"] || b["Remarques & Suivi"];
            if (!patAna && b["Anatomopathologie"]) patAna = b["Anatomopathologie"];
            const bScs = stripSheetSuiviPlaceholders(b["Suivi (CS de suivi)"] || "");
            if (!patSuiviCs && bScs) patSuiviCs = bScs;
          }
        }
        for (const a of (appData.actes || [])) {
          if (normName(a["Identité Patient"]) === patNorm) {
            if (!patMat && a["Matériel utilisé"]) patMat = a["Matériel utilisé"];
            if (!patRem && (a["Remarques (Bloc)"] || a["Remarques & Suivi"])) patRem = a["Remarques (Bloc)"] || a["Remarques & Suivi"];
            const aScs = stripSheetSuiviPlaceholders(a["Suivi (CS de suivi)"] || "");
            if (!patSuiviCs && aScs) patSuiviCs = aScs;
          }
        }
        for (const c of (appData.Consultations || [])) {
          if (normName(c["Identité Patient"]) === patNorm) {
            const cScs = stripSheetSuiviPlaceholders(c["Remarques de suivi"] || "");
            if (cScs && (!patSuiviCs || (/—\\s*CR de consultation dicté/i.test(cScs) && !/—\\s*CR de consultation dicté/i.test(patSuiviCs)))) {
              patSuiviCs = cScs;
            }
          }
        }
      }

      return {
        materiel: stored.materiel !== undefined && stored.materiel !== "" ? stored.materiel : patMat,
        remarques: stored.remarques !== undefined && stored.remarques !== "" ? stored.remarques : patRem,
        anapath: stored.anapath !== undefined && stored.anapath !== "" ? stored.anapath : patAna,
        suivi_cs: storedSuiviCs !== "" ? storedSuiviCs : patSuiviCs,
        cr_valide: stored.cr_valide || "",
        orbis_ok: stored.orbis_ok || "",
        updated_at: stored.updated_at || ""
      };
    }

    // Données JSON passées dans onclick='…' : encodeURIComponent laisse passer l'apostrophe (« d'avril »), qui casse le clic.
    function encAttrJson(obj) { return encodeURIComponent(JSON.stringify(obj)).replace(/'/g, "%27"); }
    function escHtmlAttr(s) {
      return String(s || "")
        .replace(/&/g, "&amp;")
        .replace(/"/g, "&quot;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
    }

    async function saveSuiviFromDom(suiviKey, encodedMeta, prefix = "", closeAfter = false) {
      const matEl = document.getElementById((prefix || "") + "mat-" + suiviKey);
      const remEl = document.getElementById((prefix || "") + "rem-" + suiviKey);
      const anaEl = document.getElementById((prefix || "") + "ana-" + suiviKey);
      const scsEl = document.getElementById((prefix || "") + "scs-" + suiviKey);
      const statusEl = document.getElementById((prefix || "") + "status-" + suiviKey);
      if (!matEl && !remEl && !anaEl && !scsEl) return;
      const materiel = matEl ? matEl.value.trim() : "";
      const remarques = remEl ? remEl.value.trim() : "";
      const anapath = anaEl ? anaEl.value.trim() : "";
      const suivi_cs = stripSheetSuiviPlaceholders(scsEl ? scsEl.value.trim() : "");
      let meta = {};
      try {
        meta = JSON.parse(decodeURIComponent(encodedMeta));
      } catch (e) {}

      const entry = {
        suivi_key: suiviKey,
        row: meta.row || 0,
        patient_name: meta.patient || "",
        ipp: meta.ipp || "",
        iso_date: meta.isoDate || "",
        category: meta.category || "",
        title: meta.title || "",
        materiel,
        remarques,
        anapath,
        suivi_cs,
        cr_valide: (suiviBlocMap[suiviKey] && suiviBlocMap[suiviKey].cr_valide) || "",
        orbis_ok: (suiviBlocMap[suiviKey] && suiviBlocMap[suiviKey].orbis_ok) || "",
        updated_at: new Date().toISOString()
      };
      const patNorm = normName(meta.patient);
      if (patNorm) {
        const nextHasDicte = /—\\s*CR de consultation dicté/i.test(suivi_cs);
        for (const vMap of Object.values(suiviBlocMap)) {
          if (vMap && normName(vMap.patient_name) === patNorm) {
            vMap.materiel = materiel;
            vMap.remarques = remarques;
            vMap.anapath = anapath;
            const prevHasDicte = /—\\s*CR de consultation dicté/i.test(String(vMap.suivi_cs || ""));
            if (vMap.suivi_key === suiviKey || !prevHasDicte || nextHasDicte) {
              vMap.suivi_cs = suivi_cs;
            }
            vMap.updated_at = entry.updated_at;
          }
        }
      }
      suiviBlocMap[suiviKey] = entry;
      try {
        localStorage.setItem(STORAGE_SUIVI_KEY, JSON.stringify(suiviBlocMap));
      } catch (e) {}

      // Mettre à jour en mémoire dans appData.actes, appData.Biopsies et appData.Consultations pour ce patient
      if (patNorm) {
        for (const r of (appData.actes || [])) {
          if ((meta.category === "acte" && meta.row && r._row === meta.row) || normName(r["Identité Patient"]) === patNorm) {
            r["Matériel utilisé"] = materiel;
            r["Remarques (Bloc)"] = remarques;
            r["Suivi (CS de suivi)"] = suivi_cs;
          }
        }
        for (const r of (appData.Biopsies || [])) {
          if ((meta.category === "biopsie" && meta.row && r._row === meta.row) || normName(r["Identité Patient"]) === patNorm) {
            r["Matériel utilisé"] = materiel;
            r["Remarques (Bloc)"] = remarques;
            r["Anatomopathologie"] = anapath;
            r["Suivi (CS de suivi)"] = suivi_cs;
          }
        }
        for (const r of (appData.Consultations || [])) {
          if ((meta.category === "cs" && meta.row && r._row === meta.row) || normName(r["Identité Patient"]) === patNorm) {
            r["Remarques de suivi"] = suivi_cs;
          }
        }
      }

      const hasAny = Boolean(materiel || remarques || anapath || suivi_cs);
      const boxDomId = (prefix || "") + "box-" + suiviKey;
      const btnEl = document.getElementById("btn-" + boxDomId);
      const badgeEl = document.getElementById((prefix || "") + "btnbadge-" + suiviKey);
      if (btnEl) btnEl.classList.toggle("has-saved", hasAny);
      if (badgeEl) badgeEl.textContent = hasAny ? "✓" : "";
      if (meta.isoDate) {
        const secTa = document.getElementById("sec-mail-ta-" + meta.isoDate);
        if (secTa && typeof buildMorningSecMailText === "function") {
          secTa.value = buildMorningSecMailText(meta.isoDate);
        }
      }

      if (closeAfter) {
        const boxEl = document.getElementById(boxDomId);
        const chevEl = document.getElementById("chev-" + boxDomId);
        if (boxEl) boxEl.classList.remove("open");
        if (chevEl) chevEl.textContent = "▸";
        openBlocNoteIds.delete(boxDomId);
      }

      if (statusEl) {
        statusEl.textContent = "⏳ Sync GSheet...";
      }
      updateKpis();

      const savedPin = localStorage.getItem(STORAGE_PIN_KEY);
      if (!savedPin) return;
      try {
        const wRes = await callApi("save_suivi", { entry: entry });
        if (wRes && wRes.status === "ok" && statusEl) {
          statusEl.textContent = "✓ GSheet synchronisé";
        }
      } catch (e) {
        if (statusEl) statusEl.textContent = "✓ Sauvegardé (local)";
      }
    }

    // Case « CR Orbis » : mémo personnel « CR validé sur Orbis » (stocké avec les notes de la fiche, synchronisé).
    function toggleOrbisOk(suiviKey, encodedMeta, prefix, cb, event) {
      if (event) event.stopPropagation();
      const val = cb.checked ? new Date().toISOString() : "";
      const cur = suiviBlocMap[suiviKey] || {};
      suiviBlocMap[suiviKey] = Object.assign({}, cur, { suivi_key: suiviKey, orbis_ok: val });
      const lbl = cb.closest(".orbis-ok");
      if (lbl) lbl.classList.toggle("checked", cb.checked);
      saveSuiviFromDom(suiviKey, encodedMeta, prefix || "", false);
    }

    function getPersoStableKey(item) {
      if (!item) return "";
      const dt = String(item["Date"] || "").trim();
      const subj = String(item["Sujet / Objet"] || "").trim().toLowerCase().replace(/\\s+/g, " ");
      return `${dt}__${subj}`;
    }

    // Règle Thomas : un mail traité par quelqu'un d'autre (collègue, secrétariat) SANS le solliciter
    // personnellement (@TL / Thomas / Lefèvre + question ou attente) est considéré comme Répondu.
    const PERSO_ME_RE = /@tl([^a-z]|$)|(^|[^a-z@])tl([^a-z]|$)|thomas|lef[eè]vre/i;
    const PERSO_ASK_RE = /attente|en cours|à confirmer|a confirmer|question|[?]|avis/i;
    const PERSO_REPLY_RE = /répondu|repondu|routé|route vers|programmé|reprogramm|confirmé|validé|valide par|traité|pris en charge|prise en charge|maintenue|calé|noté|dans l'agenda|demandé à|demandé par|récusé|annulé|fait |@(mh|mp|hm|ya|sl|al|ml)([^a-z]|$)/i;
    function derivePersoStatus(item) {
      const st = String(item["Statut"] || "").trim();
      const note = String(item["Date Réponse / Note"] || "").trim();
      const stl = st.toLowerCase();
      const isNon = !st || stl.startsWith("non") || stl.startsWith("à répondre") || stl.startsWith("a repondre");
      const txt = st + " " + note;
      if (PERSO_ME_RE.test(txt) && (isNon || PERSO_ASK_RE.test(txt))) return "Non répondu";
      if (!isNon) return "Répondu";
      if (PERSO_REPLY_RE.test(note)) return "Répondu";
      return "Non répondu";
    }

    function loadPersoWithLocalStatus(cloudPersoMap) {
      let savedMap = {};
      try {
        savedMap = JSON.parse(localStorage.getItem(STORAGE_PERSO_KEY) || "{}");
      } catch (e) {}
      let changed = false;
      for (const k of Object.keys(savedMap)) {
        if (/^\\d+$/.test(k)) {
          delete savedMap[k];
          changed = true;
        }
      }
      if (cloudPersoMap && typeof cloudPersoMap === "object") {
        for (const k of Object.keys(cloudPersoMap)) {
          if (/^\\d+$/.test(k)) continue;
          const cVal = cloudPersoMap[k];
          const lVal = savedMap[k];
          if (cVal && typeof cVal === "object" && cVal.status) {
            if (!lVal || typeof lVal !== "object" || !lVal.updated_at || cVal.updated_at >= lVal.updated_at) {
              savedMap[k] = cVal;
              changed = true;
            }
          } else if (typeof cVal === "string" && !lVal) {
            savedMap[k] = cVal;
            changed = true;
          }
        }
      }
      if (changed) {
        try {
          localStorage.setItem(STORAGE_PERSO_KEY, JSON.stringify(savedMap));
        } catch (e) {}
      }
      return DEFAULT_QUESTIONS_PERSO.map((item, idx) => {
        const sKey = getPersoStableKey(item);
        const entry = sKey ? savedMap[sKey] : undefined;
        const resolvedStatus = (entry && typeof entry === "object" && entry.status)
          ? entry.status
          : (typeof entry === "string" ? entry : derivePersoStatus(item));
        return {
          ...item,
          _statutDetail: item["Statut"] || "",
          _row: Number(item._row) > 0 ? Number(item._row) : (idx + 1),
          "Statut": resolvedStatus
        };
      });
    }

    // Règle Thomas : un avis traité par un collègue / le secrétariat (programmé, annulé, récusé,
    // à programmer…) SANS solliciter @TL personnellement est considéré comme Répondu.
    // Accepte une ligne d'avis (objet) ou directement le texte du statut.
    function isAvisAnswered(aOrSt) {
      const isObj = aOrSt && typeof aOrSt === "object";
      const st = String(isObj ? (aOrSt["Statut Réponse"] || "") : (aOrSt || "")).trim();
      const s = st.toLowerCase();
      if (s.startsWith("répondu") || s.startsWith("repondu")) return true;
      if (!s || s.startsWith("non") || s.startsWith("à traiter") || s.startsWith("a traiter")) return false;
      const dec = isObj ? String(aOrSt["Décision & Suite donnée"] || "") : "";
      const meRe = /@tl([^a-z]|$)|(^|[^a-z@])tl([^a-z]|$)|thomas|lef[eè]vre/i;
      const askRe = /attente|en cours|à confirmer|a confirmer|question|[?]/i;
      if (meRe.test(s) && askRe.test(s)) return false;
      if (/attente (avis|de réponse|réponse|retour)|en attente( *\(|$| de r)|en cours|à revoir|a revoir/i.test(s)) return false;
      if (isObj && meRe.test(dec) && /demande à @?tl|attente @?tl|@tl *\?|à confirmer \(@?tl/i.test(dec)) return false;
      return true;
    }

    const AVIS_INTERV_REGEX = /biopsie|microbiopsie|cryo|radiofr[ée]quence|\brf\b|cimento|vert[ée]broplastie|alcoolisation|scl[ée]roth[ée]rapie|vissage|embolisation|[ée]lectrochimioth[ée]rapie|\bect\b|infiltration|ponction|test\s+anesth|neurolyse|prp|acide\s+hyaluronique|ablation|percutan[ée]|traitement\s+local|radiologue\s+interventionnel|avis\s+ri\b|hdj\s+radio|achard\s*-1|cs\s+anesth|consultation\s+d'anesth/i;

    function getAvisCategory(a) {
      if (!a) return "diagnostic";
      const explicit = String(a["Catégorie Avis"] || a["Catégorie d'avis"] || a["Catégorie"] || a._category || "").trim().toLowerCase();
      if (explicit.includes("interv")) return "interventionnel";
      if (explicit.includes("diag")) return "diagnostic";
      const mot = String(a["Motif de l'avis / Question clinique"] || "");
      const dec = String(a["Décision & Suite donnée"] || "");
      const txt = `${mot} ${dec}`;
      const low = txt.toLowerCase();
      if (low.includes("complément tdm à visée diagnostique") || low.includes("biopsié en cs ce")) {
        return "diagnostic";
      }
      return AVIS_INTERV_REGEX.test(txt) ? "interventionnel" : "diagnostic";
    }

    function getAvisSortMeta(a) {
      const dd = String((a && a["Date Demande"]) || "").trim();
      const dr = String((a && a["Date Réponse"]) || "").trim();
      const isoDate = parseFrDateToIso(dd) || parseFrDateToIso(dr) || "";
      const timeMatches = [...dd.matchAll(/(\\d{1,2})\\s*[h:]\\s*(\\d{0,2})/gi)];
      let minutes = -1;
      let hasExplicitTime = false;
      if (timeMatches.length > 0) {
        const tm = timeMatches[timeMatches.length - 1];
        minutes = parseInt(tm[1], 10) * 60 + (tm[2] ? parseInt(tm[2], 10) : 0);
        hasExplicitTime = true;
      } else if (dr) {
        const drIso = parseFrDateToIso(dr) || "";
        if (!drIso || !isoDate || drIso === isoDate) {
          const drTimeMatches = [...dr.matchAll(/(\\d{1,2})\\s*[h:]\\s*(\\d{0,2})/gi)];
          if (drTimeMatches.length > 0) {
            const tm = drTimeMatches[drTimeMatches.length - 1];
            minutes = parseInt(tm[1], 10) * 60 + (tm[2] ? parseInt(tm[2], 10) : 0);
          }
        }
      }
      return {
        isoDate: isoDate || "0000-00-00",
        rawIso: isoDate,
        minutes: minutes,
        hasExplicitTime: hasExplicitTime,
        row: Number((a && a._row) || 0)
      };
    }

    function sortAvisChronologically(rows, order = avisSortOrder) {
      const dir = order === "asc" ? 1 : -1;
      return [...(rows || [])].sort((a, b) => {
        const ma = getAvisSortMeta(a);
        const mb = getAvisSortMeta(b);
        if (ma.isoDate !== mb.isoDate) {
          return dir * ma.isoDate.localeCompare(mb.isoDate);
        }
        if (ma.minutes >= 0 && mb.minutes >= 0 && ma.minutes !== mb.minutes) {
          return dir * (ma.minutes - mb.minutes);
        }
        if (ma.hasExplicitTime !== mb.hasExplicitTime) {
          return dir * (ma.hasExplicitTime ? 1 : -1);
        }
        return dir * (ma.row - mb.row);
      });
    }

    function applyLocalAvisStatus(avisRows) {
      let localAvis = {};
      try {
        localAvis = JSON.parse(localStorage.getItem(STORAGE_AVIS_KEY) || "{}");
      } catch (e) {}
      const mapped = (avisRows || []).map(a => {
        const key = String(a._row || "");
        const patKey = normName(a["Identité Patient"]);
        const override = (patKey ? localAvis[patKey] : null) || localAvis[key];
        if (override && (override.status || override.category)) {
          return {
            ...a,
            "Statut Réponse": override.status || a["Statut Réponse"],
            "Médecin Répondant (Radio B)": override.repondant || a["Médecin Répondant (Radio B)"],
            "Catégorie Avis": override.category || a["Catégorie Avis"] || ""
          };
        }
        return a;
      });
      return sortAvisChronologically(mapped, avisSortOrder);
    }

    function cleanTimedRows(rows) {
      return (rows || []).filter(r => {
        const pat = String(r["Identité Patient"] || "").trim();
        const dt = String(r["Date"] || "").trim();
        if (!pat || dt.includes("SEMAINE")) return false;
        return true;
      }).map(r => {
        if (!r["Type d'acte / Consultation"] && r["Intervention"]) {
          return { ...r, "Type d'acte / Consultation": r["Intervention"] };
        }
        return r;
      });
    }

    function normalizeDataRows(rows) {
      return (rows || []).map(r => {
        if (r["Identité Patient"]) return r;
        // Fallback si l'ancien cache avait utilisé la ligne 8 comme clés
        const keys = Object.keys(r).filter(k => k !== "_row");
        if (keys.length >= 9) {
          return {
            _row: r._row,
            "Médecin correspondant": r[keys[0]],
            "Identité Patient": r[keys[1]],
            "N° Dossier / IPP": r[keys[2]],
            "Coordonnées / DDN": r[keys[3]],
            "Type d'Intervention / Suivi": r[keys[4]],
            "Échéance / Rendez-vous": r[keys[5]],
            "Médecin Référent": r[keys[6]],
            "Statut": r[keys[7]],
            "Instructions & Remarques Cliniques": r[keys[8]]
          };
        }
        return r;
      }).filter(r => String(r["Identité Patient"] || "").trim() !== "");
    }

    function applySheetData(data, syncedAt) {
      data = sanitizeDeep(data || {});
      if (Array.isArray(data.personal_rdvs)) PERSONAL_MAIL_RDVS = data.personal_rdvs;
      if (Array.isArray(data.questions_perso)) DEFAULT_QUESTIONS_PERSO = data.questions_perso;
      if (data.patient_crs && typeof data.patient_crs === "object") PREBUILT_PATIENT_CRS = data.patient_crs;
      if (data && data.suivi_bloc) {
        loadSuiviBlocMap(data.suivi_bloc);
      } else {
        loadSuiviBlocMap(null);
      }
      const rawAvis = (data.Demandes_avis || []).filter(a => String(a["Identité Patient"] || "").trim() !== "");
      appData = {
        Data: normalizeDataRows(data.Data),
        Demandes_avis: applyLocalAvisStatus(rawAvis),
        Questions_perso: loadPersoWithLocalStatus(data && data.perso_status ? data.perso_status : null),
        Consultations: cleanTimedRows(data.Consultations),
        Imagerie_Anesthesie: cleanTimedRows(data.Imagerie_Anesthesie),
        Biopsies: cleanTimedRows(data.Biopsies),
        actes: cleanTimedRows(data.actes),
        gardes: (data.gardes && Object.keys(data.gardes).length > 0) ? Object.assign({}, DEFAULT_GARDES_HIVER, data.gardes) : DEFAULT_GARDES_HIVER
      };
      const timeStr = syncedAt ? new Date(syncedAt).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) : "";
      document.getElementById("sync-status-text").textContent = timeStr ? `Sync ${timeStr}` : "Synchronisé";
      updateKpis();
      renderCurrentTab();
    }

    function updateKpis() {
      try {
        const todayIsoKpi = dateToIso(new Date());
        const allEvs = getAllTimedEvents();
        const isMineFilter = (activiteScope === "mine");
        const upcomingActes = allEvs.filter(e => e.category === "acte" && e.isoDate && e.isoDate >= todayIsoKpi && (isMineFilter ? e.isMine : true)).length;
        const upcomingBio = allEvs.filter(e => e.category === "biopsie" && e.isoDate && e.isoDate >= todayIsoKpi && (isMineFilter ? e.isMine : true)).length;
        const upcomingCs = allEvs.filter(e => e.category === "cs" && e.isoDate && e.isoDate >= todayIsoKpi && (isMineFilter ? e.isMine : true)).length;
        document.getElementById("kpi-actes").textContent = upcomingActes;
        document.getElementById("kpi-biopsies").textContent = upcomingBio;
        document.getElementById("kpi-cs").textContent = upcomingCs;
      } catch (e) {
        document.getElementById("kpi-actes").textContent = appData.actes.length;
        document.getElementById("kpi-biopsies").textContent = appData.Biopsies.length;
        document.getElementById("kpi-cs").textContent = appData.Consultations.length;
      }

      const intervAvis = (appData.Demandes_avis || []).filter(a => getAvisCategory(a) === "interventionnel");
      const diagAvis = (appData.Demandes_avis || []).filter(a => getAvisCategory(a) === "diagnostic");
      const nonRepInterv = intervAvis.filter(a => !isAvisAnswered(a)).length;
      const nonRepDiag = diagAvis.filter(a => !isAvisAnswered(a)).length;
      const elKpiInterv = document.getElementById("kpi-avis-interv");
      if (elKpiInterv) elKpiInterv.textContent = nonRepInterv > 0 ? `${nonRepInterv} à rép.` : intervAvis.length;
      const elKpiDiag = document.getElementById("kpi-avis-diag");
      if (elKpiDiag) elKpiDiag.textContent = nonRepDiag > 0 ? `${nonRepDiag} à rép.` : diagAvis.length;

      const nonRepPerso = appData.Questions_perso.filter(q => String(q["Statut"] || "").toLowerCase().includes("non")).length;
      document.getElementById("kpi-perso").textContent = nonRepPerso > 0 ? `${nonRepPerso} à rép.` : appData.Questions_perso.length;
      const bPerso = document.getElementById("badge-perso-non");
      if (bPerso) {
        bPerso.style.display = nonRepPerso > 0 ? "inline-block" : "none";
        bPerso.textContent = nonRepPerso;
      }

      const bSuivi = document.getElementById("badge-suivi-cnt");
      if (bSuivi) {
        try {
          const todayIsoNow = dateToIso(new Date());
          const myGestesCnt = getAllTimedEvents().filter(e => (e.category === "acte" || e.category === "biopsie") && e.isMine && e.isoDate && e.isoDate <= todayIsoNow).length;
          bSuivi.style.display = myGestesCnt > 0 ? "inline-block" : "none";
          bSuivi.textContent = myGestesCnt;
        } catch (e) {}
      }
    }

    function parseFrDateToIso(dStr) {
      if (!dStr) return null;
      const s = String(dStr).trim();
      const m = s.match(/^(\\d{1,2})[\\/\\-](\\d{1,2})[\\/\\-](\\d{4})$/);
      if (m) return `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`;
      const allMatches = [...s.matchAll(/(\\d{1,2})[\\/\\-](\\d{1,2})[\\/\\-](\\d{4})/g)];
      if (!allMatches.length) return null;
      const isos = allMatches.map(x => `${x[3]}-${x[2].padStart(2, "0")}-${x[1].padStart(2, "0")}`).sort();
      return isos[isos.length - 1];
    }

    function dateToIso(d) {
      return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }

    function getGardeForIso(isoDate) {
      const gMap = (appData && appData.gardes) ? appData.gardes : DEFAULT_GARDES_HIVER;
      return gMap[isoDate] || null;
    }

    function postColorClass(label) {
      const l = String(label || "").toLowerCase();
      if (l.includes("ferme") || l.includes("fermé") || l.includes("maintenance")) return "post-closed";
      if (l.includes("1/2 journée libre") || l.includes("demi") || l.includes("repos") || l.includes("cong")) return "post-libre";
      if (l.includes("jardin des plantes") || l.includes("jdp") || l.includes("geoffroy") || l.includes("gsh") || l.includes("libéral") || l.includes("clinique du sport")) return "post-liberal";
      if (l.includes("masterclass") || l.includes("formation") || l.includes("staff") || l.includes("anapath") || l.includes("séminaire")) return "post-staff";
      if (l.includes("achard")) return "post-tdm-achard";
      if (l.includes("geste")) return "post-gestes";
      if (l.includes("consult") || l.includes("ucsa")) return "post-cs";
      if (l.includes("écho") || l.includes("echo")) return "post-echo";
      if (l.includes("irm")) return "post-irm";
      if (l.includes("ollier") || l.includes("sau") || l.includes("allura")) return "post-sau";
      return "post-libre";
    }

    function getMyVacationForIso(isoDate) {
      const manual = MY_VACATIONS[isoDate];
      // 1. Congés / vacances : jamais de vacation habituelle (seuls les jours fériés gardent leur libellé)
      const conge = getCongeForIso(isoDate);
      if (conge) {
        if (manual && /férié/i.test(manual.am[0] || "")) return Object.assign({}, manual, { isConge: true });
        return { am: [conge.label], pm: [conge.label], note: conge.note || conge.label, offCochin: true, isConge: true };
      }
      // 2. Journée hors Cochin saisie à la main (formation, libéral, férié…) ou forçage manuel
      if (manual && (manual.offCochin || manual.manual)) return manual;
      // 3. Dernier planning d'Anne-Marie (prend en compte ses modifications V2, V3, V4…)
      const auto = MY_PLANNING_AUTO[isoDate];
      if (auto) {
        const am = auto.am.length ? auto.am : (manual ? manual.am : ["Pas de vacation programmée"]);
        const pm = auto.pm.length ? auto.pm : (manual ? manual.pm : ["Pas de vacation programmée"]);
        const isOff = l => /libre|férié|pas de vacation/i.test(l || "");
        return { am, pm, note: manual ? manual.note : "", offCochin: am.every(isOff) && pm.every(isOff) };
      }
      if (manual) return manual;
      const [y, m, d] = isoDate.split("-").map(Number);
      const dt = new Date(y, m - 1, d, 12, 0, 0);
      const dow = dt.getDay();
      if (dow === 0 || dow === 6) return { am: ["Week-end"], pm: ["Week-end"], note: "", offCochin: true };
      if (dt < new Date(2026, 10, 2)) return { am: ["Stage Pitié-Salpêtrière"], pm: ["Stage Pitié-Salpêtrière"], note: "Avant prise de poste Cochin (02/11)", offCochin: true };
      // À partir du jeudi 7 janvier 2027 : vacations libérales fixes du jeudi (Catherine Deforge)
      if (dow === 4 && dt >= new Date(2027, 0, 7)) {
        return {
          am: ["Libéral : IRM Jardin des Plantes (JDP)"],
          pm: ["Libéral : Infiltrations Clinique Geoffroy St-Hilaire (GSH)"],
          note: "Clinique du Sport / JDP / GSH — Interlocuteur : Catherine Deforge",
          offCochin: true
        };
      }
      const def = MAQUETTE_DEFAULT_DOW[dow];
      return { am: def.am, pm: def.pm, note: "", offCochin: def.offCochin };
    }

    // Maquette hebdomadaire complète du service (Modèle Nov 2026 avec postes fermés et 1/2 journées libres)
    const GENERAL_MAQUETTE_DOW = {
      1: {
        am: [
          { poste: "ECHO", doc: "HAMMOUD" },
          { poste: "GESTES (C)", doc: "HM" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "YA" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "FERMÉ", closed: true },
          { poste: "IRM 3T", doc: "FERMÉ", closed: true },
          { poste: "IRM 1,5T", doc: "FERMÉ", closed: true },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "CONSULTATION", doc: "TL" },
          { poste: "UCSA", doc: "TL" },
          { poste: "STAFF", doc: "TL (méta OS)" },
          { poste: "1/2 journée libre", doc: "SL/MH" }
        ],
        pm: [
          { poste: "GESTES (C)", doc: "TL" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "TL" },
          { poste: "TDM OLLIER 3", doc: "YA" },
          { poste: "TDM ACHARD 1", doc: "FERMÉ", closed: true },
          { poste: "IRM", doc: "FEYDY" },
          { poste: "ECHO", doc: "HM" },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "STAFF", doc: "HM (Cirtal/Ewing)" },
          { poste: "1/2 journée libre", doc: "SL/MH" }
        ]
      },
      2: {
        am: [
          { poste: "ECHO", doc: "YA" },
          { poste: "GESTES (C)", doc: "MIHOUBI" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "MH" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "TL" },
          { poste: "IRM 3T", doc: "DRAPE/YANG" },
          { poste: "IRM 1,5T", doc: "AL" },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "CONSULTATION", doc: "HM" },
          { poste: "UCSA", doc: "SL" }
        ],
        pm: [
          { poste: "GESTES (C)", doc: "HM" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "SL" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "TL" },
          { poste: "IRM", doc: "FERMÉ", closed: true },
          { poste: "ECHO", doc: "MH" },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "UCSA", doc: "YA" }
        ]
      },
      3: {
        am: [
          { poste: "ECHO", doc: "THEVENIN ET SL" },
          { poste: "GESTES (C)", doc: "TL" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "YA" },
          { poste: "TDM OLLIER 3", doc: "MH" },
          { poste: "TDM ACHARD 1", doc: "FERMÉ", closed: true },
          { poste: "IRM 3T", doc: "DRAPE/YANG" },
          { poste: "IRM 1,5T", doc: "MOUTOUNET" },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "1/2 journée libre", doc: "HM" }
        ],
        pm: [
          { poste: "GESTES (C)", doc: "DRAPE" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "TL" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "SEROR/YA" },
          { poste: "IRM", doc: "SL" },
          { poste: "ECHO", doc: "MIHOUBI" },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "CONSULTATION", doc: "TL" },
          { poste: "UCSA", doc: "MH" },
          { poste: "1/2 journée libre", doc: "HM" }
        ]
      },
      4: {
        am: [
          { poste: "ECHO", doc: "AL/AC" },
          { poste: "GESTES (C)", doc: "RUBINI" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "MH" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "HM" },
          { poste: "IRM 3T", doc: "FERMÉ", closed: true },
          { poste: "IRM 1,5T", doc: "FERMÉ", closed: true },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "CONSULTATION", doc: "SL" },
          { poste: "1/2 journée libre", doc: "TL/YA" }
        ],
        pm: [
          { poste: "GESTES (C)", doc: "SL" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "SL" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "AL/MH" },
          { poste: "IRM", doc: "AC" },
          { poste: "ECHO", doc: "MD" },
          { poste: "ALLURA", doc: "HM" },
          { poste: "CONSULTATION", doc: "FEYDY" },
          { poste: "1/2 journée libre", doc: "TL/YA" }
        ]
      },
      5: {
        am: [
          { poste: "ECHO", doc: "TL/YANG" },
          { poste: "GESTES (C)", doc: "MH" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "AC" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "FERMÉ", closed: true },
          { poste: "IRM 3T", doc: "HM" },
          { poste: "IRM 1,5T", doc: "YA" },
          { poste: "ALLURA", doc: "FERMÉ", closed: true }
        ],
        pm: [
          { poste: "GESTES (C)", doc: "YA" },
          { poste: "TDM OLLIER 4 (SAU)", doc: "HM" },
          { poste: "TDM OLLIER 3", doc: "FERMÉ", closed: true },
          { poste: "TDM ACHARD 1", doc: "AC/SL" },
          { poste: "IRM", doc: "TL" },
          { poste: "ECHO", doc: "FERMÉ", closed: true },
          { poste: "ALLURA", doc: "FERMÉ", closed: true },
          { poste: "CONSULTATION", doc: "MH" }
        ]
      }
    };

    const DOC_CODE_MAP = {
      "TL": "Dr LEFEVRE Thomas Jean",
      "MP": "Dr TALABARD Marie-Pauline",
      "MPT": "Dr TALABARD Marie-Pauline",
      "HM": "Dr MONNIER Hippolyte",
      "MH": "Dr HAMADOUCHE Macil",
      "SL": "Dr LUSI Stéphano",
      "YA": "Dr ALLEL Yazid",
      "AL": "Dr LAPORTE Amandine",
      "AC": "Dr COSTEA Adina",
      "FEYDY": "Pr FEYDY Antoine",
      "DRAPE": "Pr DRAPÉ Jean-Luc",
      "YANG": "Dr YANG",
      "MIHOUBI": "Dr MIHOUBI Fadila",
      "MD": "Dr MIHOUBI Fadila",
      "SEROR": "Dr SEROR Paul",
      "RUBINI": "Dr RUBINI",
      "THEVENIN": "Dr THÉVENIN",
      "MOUTOUNET": "Dr MOUTOUNET",
      "HAMMOUD": "Dr HAMMOUD"
    };

    function expandDocString(docCodeStr) {
      if (!docCodeStr) return "";
      const clean = String(docCodeStr).replace(/\\(.*?\\)/g, "").trim();
      const parts = clean.split(/[\\/&,]+|\\s+ET\\s+/i).map(s => s.trim()).filter(Boolean);
      const expanded = parts.map(p => DOC_CODE_MAP[p.toUpperCase()] || p);
      return expanded.join(" / ");
    }

    function getGeneralPlanningBaseForIso(isoDate) {
      if (GENERAL_PLANNING_NOV[isoDate]) return GENERAL_PLANNING_NOV[isoDate];
      if (!isoDate) return { am: [], pm: [] };
      const [y, m, d] = isoDate.split("-").map(Number);
      const dt = new Date(y, m - 1, d, 12, 0, 0);
      const dow = dt.getDay();
      if (GENERAL_MAQUETTE_DOW[dow]) return GENERAL_MAQUETTE_DOW[dow];
      return { am: [], pm: [] };
    }

    function getGeneralPlanningForIso(isoDate) {
      const base = getGeneralPlanningBaseForIso(isoDate);
      if (!isoDate) return base;
      const conge = getCongeForIso(isoDate);
      const closures = (FERMETURES_POSTES || []).filter(f => isoDate >= f.start && isoDate <= f.end);
      if (!conge && !closures.length) return base;
      const tlRe = /(^|[^A-Z])TL([^A-Z]|$)/;
      const adjust = items => (items || []).map(it => {
        if (closures.some(f => String(f.poste).toUpperCase() === String(it.poste).toUpperCase())) {
          return { poste: it.poste, doc: "FERMÉ", closed: true };
        }
        if (conge && !it.closed && tlRe.test(String(it.doc || "").toUpperCase())) {
          const rest = String(it.doc).replace(/\\(.*?\\)/g, "").split(/[\\/,]/).map(x => x.trim()).filter(x => x && !/^TL\\b/i.test(x));
          if (it.demiOff || /staff/i.test(it.poste)) return rest.length ? { ...it, doc: rest.join("/") } : null;
          return { ...it, doc: rest.length ? rest.join("/") : "À pourvoir (TL en congés)" };
        }
        return it;
      }).filter(Boolean);
      return { am: adjust(base.am), pm: adjust(base.pm) };
    }

    function formatVacationPosteLabel(posteStr, periodKey) {
      const s = String(posteStr || "");
      const up = s.toUpperCase();
      if (/\\([0-9]/.test(s)) return s;
      const isPm = periodKey === "pm";
      if (up.includes("IRM") && !up.includes("SANS IRM") && !up.includes("JDP")) return `${s} (${isPm ? "13h" : "7h45"})`;
      if (up.includes("ECHO") || up.includes("ÉCHO")) return `${s} (${isPm ? "14h" : "9h"})`;
      if (up.includes("GESTES")) return `${s} (${isPm ? "14h" : "9h"})`;
      if (isPm && (up.includes("CONSULT") || up === "CS")) return `${s} (14h–15h)`;
      if (isPm && up.includes("LECTURE")) return `${s} (14h–16h)`;
      if (up.includes("SAU") || up.includes("OLLIER 4")) return `${s} (8h–18h30)`;
      return s;
    }

    function internePosteKey(label) {
      const l = String(label || "").toLowerCase();
      if (/achard/.test(l)) return "achard";
      if (/sau|ollier\s*4/.test(l)) return "sau";
      if (/ollier\s*3|ollier diag/.test(l)) return "ollier3";
      if (/allura/.test(l)) return "allura";
      if (/gestes|poste\s*c\b/.test(l)) return "gestes";
      if (/[ée]cho/.test(l)) return "echo";
      if (/irm/.test(l)) return "irm";
      return "";
    }
    function getInternesForPoste(iso, periodKey, label) {
      const key = internePosteKey(label);
      const day = iso && INTERNES_BY_DAY[iso];
      if (!key || !day) return [];
      const names = (day[periodKey] || []).filter(([p]) => internePosteKey(p) === key).map(([, n]) => n);
      return [...new Set(names)];
    }

    // Lien Teams récurrent de la RCP Méta-Os du lundi (envoyé par @MP sur WhatsApp le 14/12/2026)
    const RCP_META_OS_TEAMS_URL = "https://teams.microsoft.com/l/meetup-join/19%3ameeting_N2RjN2UwMzItYzhkMC00NWVjLTg3ZGMtZTgyMDY5OGQ2OTIy%40thread.v2/0?context=%7b%22Tid%22%3a%22905eea10-a76c-4815-8160-ba433c63cfd5%22%2c%22Oid%22%3a%2281478ee9-04a1-4fba-a270-1107b659274d%22%7d";
    const RCP_META_OS_NO_SESSION = new Set(["2026-12-21"]); // pas de RCP annoncée (@MP, synthèse 07/12)
    function isRcpMetaOsPoste(txt) { return /rcp\\s*m[ée]ta[\\s-]*os/i.test(String(txt || "")); }
    function rcpTeamsLinkHtml(iso, cls = "post-pill post-staff") {
      if (iso && RCP_META_OS_NO_SESSION.has(iso)) return `<span class="${cls}" style="opacity:.6;">Pas de RCP Méta-Os</span>`;
      return `<a class="${cls}" href="${RCP_META_OS_TEAMS_URL}" target="_blank" rel="noopener" onclick="event.stopPropagation();" style="text-decoration:none;cursor:pointer;" title="Rejoindre la RCP Méta-Os sur Teams">📹 RCP Méta-Os · Teams</a>`;
    }

    function renderPostPills(items, isGeneral, periodKey = "am", showHours = true, iso = "") {
      if (!items || items.length === 0) return `<span class="post-pill post-libre">-</span>`;
      if (!isGeneral) {
        return items.map(txt => {
          if (isRcpMetaOsPoste(txt)) return rcpTeamsLinkHtml(iso, `post-pill ${postColorClass(txt)}`);
          const ints = getInternesForPoste(iso, periodKey, txt);
          const intHtml = ints.length ? `<span class="post-pill-interne">👩‍⚕️ ${ints.join(" / ")}</span>` : "";
          return `<span class="post-pill ${postColorClass(txt)}">${showHours ? formatVacationPosteLabel(txt, periodKey) : txt}${intHtml}</span>`;
        }).join("");
      }
      return items.map(it => {
        const isClosed = Boolean(it.closed || /ferm[eé]|maintenance/i.test(String(it.doc || "")));
        const isMe = /\\bTL\\b|lefevre/i.test(it.doc);
        const cls = isClosed ? "post-closed" : postColorClass(it.poste);
        const docIcon = isClosed ? (/maintenance/i.test(it.doc) ? "🔧 " : "🔒 ") : "";
        const pLbl = (showHours && !isClosed) ? formatVacationPosteLabel(it.poste, periodKey) : it.poste;
        if (!isClosed && isRcpMetaOsPoste(it.poste)) return rcpTeamsLinkHtml(iso, `post-pill ${cls}`);
        return `<span class="post-pill ${cls}" style="${isMe ? "box-shadow:0 0 0 1.5px #0284C7;" : ""}">${pLbl} : <strong>${docIcon}${it.doc}</strong></span>`;
      }).join("");
    }

    // Table de sécurité Priorité 1 (désignation explicite dans les mails reçus)
    const EXPLICIT_EMAIL_DOC_BY_KEY = {
      "2026-10-16|huitricquentin|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-10-28|jaoualnaima|cs": { medecin: "Dr HAMADOUCHE Macil (MH)", isMine: false },
      "2026-10-30|wachtlermariebeatrice|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-10-30|cantinbaptiste|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-02|wajntrobraphael|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-02|abitbolmarc|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-02|molinasmichel|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-02|guenerymicheline|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-02|dechatregaetan|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-03|dejuniensarneckipius|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-03|bouantounalexandrefaysal|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-03|mestreausacha|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-03|mabitlaurence|cs": { medecin: "Dr TALABARD Marie-Pauline (MP)", isMine: false },
      "2026-11-17|delekianghislaine|cs": { medecin: "Dr HAMADOUCHE Macil (MH) (Écho)", isMine: false }
    };

    // Règle d'attribution en 2 niveaux :
    // 1. Priorité 1 (Mail explicite) : Si un mail désigne clairement le médecin opérateur/consultant (ex: "avec MP" = Dr TALABARD Marie-Pauline, "avec Thomas" / "@LEFEVRE Thomas Jean" = Dr LEFEVRE Thomas Jean, "avec Macil" = Dr HAMADOUCHE Macil), on privilégie ce médecin.
    // 2. Priorité 2 (Planning d'Anne-Marie V3 + Maquette) : Si le mail ne désigne pas clairement l'opérateur/consultant, on détermine le médecin via le planning d'Anne-Marie sur le poste correspondant (et si TL est au poste -> isMine = true de facto).
    function resolveEventWithPlanning(rawMedecin, title, lieu, isoDate, horaire, category, instructions, patientName) {
      const tLow = String(title || "").toLowerCase();
      const lLow = String(lieu || "").toLowerCase();
      const mRaw = String(rawMedecin || "").trim();
      const mLow = mRaw.toLowerCase();
      const remLow = String(instructions || "").toLowerCase();
      const pKey = `${isoDate || ""}|${normName(patientName)}|${category}`;

      if (EXPLICIT_EMAIL_DOC_BY_KEY[pKey]) {
        return EXPLICIT_EMAIL_DOC_BY_KEY[pKey];
      }

      // 1. Consultations d'anesthésie -> Médecin Anesthésiste
      if ((tLow.includes("anesthésie") || lLow.includes("anesth") || mLow.includes("anesth")) && !tLow.includes("arthroscanner") && !tLow.includes("écho") && !tLow.includes("echo")) {
        return { medecin: "Médecin Anesthésiste", isMine: false };
      }

      // 2. Dates non planifiées ou avant la prise de poste du 02/11/2026
      if (!isoDate) {
        const isMe = mLow.includes("lefevre") || mLow.includes("lefèvre") || /\\btl\\b/.test(mLow);
        return { medecin: mRaw || "À planifier", isMine: isMe };
      }
      const [y, m, d] = isoDate.split("-").map(Number);
      const dt = new Date(y, m - 1, d, 12, 0, 0);
      if (dt < new Date(2026, 10, 2)) {
        return { medecin: mRaw || "Service Radio B", isMine: false };
      }

      const myV = getMyVacationForIso(isoDate);

      // Ignorer l'ancienne mention générique "(Consultation RI)" si elle provient d'un cache antérieur
      const isGenericOldTag = mRaw === "Dr LEFEVRE Thomas Jean (Consultation RI)";
      const cleanMRaw = isGenericOldTag ? "" : mRaw;
      const cleanMLow = cleanMRaw.toLowerCase();

      // 3. PRIORITÉ 1 : Si le médecin opérateur/consultant est clairement désigné (MP = Marie-Pauline Talabard, TL = Thomas Lefèvre, MH = Macil Hamadouche, etc.)
      const hasExplicitTL = cleanMLow.includes("lefevre") || cleanMLow.includes("lefèvre") || /\\btl\\b/.test(cleanMLow) || /avec\\s+thomas|dr\\s+lefevre|t\\.\\s*lefevre/i.test(remLow);
      const hasExplicitMP = cleanMLow.includes("talabard") || /\\bmp\\b|\\bmpt\\b/.test(cleanMLow) || /avec\\s+mp\\b|dr\\s+talabard/i.test(remLow);
      const hasOtherExplicitDoc = /hamadouche|\\bmh\\b|monnier|\\bhm\\b|laporte|\\bal\\b|lusi|\\bsl\\b|allel|\\bya\\b|costea|\\bac\\b|feydy|drap[eé]|moutounet|yang|mihoubi|seror|rubini|th[eé]venin/i.test(cleanMLow);

      if (hasExplicitMP && !hasExplicitTL) {
        return {
          medecin: cleanMRaw.includes("TALABARD") ? cleanMRaw : "Dr TALABARD Marie-Pauline (MP)",
          isMine: false
        };
      }

      if (hasOtherExplicitDoc && !hasExplicitTL) {
        return {
          medecin: cleanMRaw,
          isMine: false
        };
      }

      // RDV explicitement à mon nom : toujours dans mon agenda (même un jour « libre »), sauf congés
      if (hasExplicitTL && !myV.isConge) {
        return {
          medecin: cleanMRaw || "Dr LEFEVRE Thomas Jean (TL)",
          isMine: true
        };
      }

      // 4. PRIORITÉ 2 : Sinon, on détermine le médecin via le planning d'Anne-Marie (Planning Novembre 2026 V3 + Maquette)
      const genPlan = getGeneralPlanningForIso(isoDate);
      const mins = parseMinutes(horaire);
      const isPm = (mins >= 13 * 60 && mins < 23 * 60);
      const halfDaySlots = isPm ? (genPlan.pm || []) : (genPlan.am || []);
      const otherHalfSlots = isPm ? (genPlan.am || []) : (genPlan.pm || []);

      let targetPostType = "TDM ACHARD 1";
      let displayPostShort = "TDM Achard 1";
      if (tLow.includes("arthroscanner") || lLow.includes("geste") || tLow.includes("scopie")) {
        targetPostType = "GESTES";
        displayPostShort = "Gestes";
      } else if (tLow.includes("écho") || tLow.includes("echo") || lLow.includes("écho") || lLow.includes("echo")) {
        targetPostType = "ECHO";
        displayPostShort = "Écho";
      } else if (tLow.includes("allura") || lLow.includes("allura") || tLow.includes("embolisation") || tLow.includes("artério")) {
        targetPostType = "ALLURA";
        displayPostShort = "Allura";
      } else if (category === "img" && (tLow.includes("irm") || lLow.includes("irm"))) {
        targetPostType = "IRM";
        displayPostShort = "IRM";
      } else if (category === "cs") {
        targetPostType = "CONSULTATION";
        displayPostShort = "Consultation";
      } else {
        targetPostType = "TDM ACHARD 1";
        displayPostShort = "TDM Achard 1";
      }

      function findMatchingDocs(slots, postType) {
        return slots.filter(s => {
          const p = String(s.poste || "").toUpperCase();
          const dc = String(s.doc || "").toUpperCase();
          if (!dc || dc === "FERME" || dc === "FERIE" || dc === "MAINTENANCE") return false;
          if (postType === "ECHO") return p.includes("ECHO");
          if (postType === "GESTES") return p.includes("GESTES");
          if (postType === "ALLURA") return p.includes("ALLURA");
          if (postType === "IRM") return p.includes("IRM");
          if (postType === "CONSULTATION") return p.includes("CONSULTATION");
          if (postType === "TDM ACHARD 1") return p.includes("ACHARD");
          return false;
        });
      }

      let matchedSlots = findMatchingDocs(halfDaySlots, targetPostType);
      if (targetPostType === "CONSULTATION" && matchedSlots.length === 0) {
        matchedSlots = findMatchingDocs(otherHalfSlots, "CONSULTATION");
      }

      if (matchedSlots.length > 0) {
        const rawCodes = matchedSlots.map(s => s.doc).join(" / ");
        const hasTL = /\\bTL\\b/i.test(rawCodes) && !myV.offCochin;
        if (hasTL) {
          return {
            medecin: `Dr LEFEVRE Thomas Jean (TL) (${displayPostShort})`,
            isMine: true
          };
        } else {
          const expandedNames = matchedSlots.map(s => expandDocString(s.doc)).join(" / ");
          return {
            medecin: `${expandedNames} (${displayPostShort})`,
            isMine: false
          };
        }
      }

      if (myV.offCochin) {
        return { medecin: cleanMRaw || "Service Radio B", isMine: false };
      }
      return { medecin: cleanMRaw || "Service Radio B", isMine: hasExplicitTL };
    }

    function getAllTimedEvents() {
      const events = [];
      for (const a of (appData.actes || [])) {
        if (!String(a["Identité Patient"] || "").trim() || String(a["Date"] || "").includes("SEMAINE")) continue;
        const iso = parseFrDateToIso(a["Date"]);
        const res = resolveEventWithPlanning(a["Médecin en charge"], a["Type d'acte / Consultation"], a["Lieu / Modalité"], iso, a["Horaire"], "acte", a["Instructions & Remarques"], a["Identité Patient"]);
        events.push({
          row: a._row || 0,
          category: "acte",
          badgeLabel: "Acte RI",
          isoDate: iso,
          dateStr: a["Date"],
          horaire: a["Horaire"] || "-",
          patient: a["Identité Patient"],
          ipp: a["N° Dossier / IPP"],
          medecin: res.medecin,
          title: a["Type d'acte / Consultation"],
          lieu: a["Lieu / Modalité"],
          remarques: a["Instructions & Remarques"],
          sheetMateriel: a["Matériel utilisé"] || "",
          sheetRemarquesSuivi: a["Remarques (Bloc)"] || a["Remarques & Suivi"] || "",
          sheetAnapath: "",
          sheetSuiviCs: a["Suivi (CS de suivi)"] || "",
          isMine: res.isMine
        });
      }
      // Un même patient ne doit apparaître qu'une fois par jour : une ligne « Biopsies » déjà présente dans « actes » (même patient/IPP, même date) est ignorée
      const gestureKeys = new Set();
      const gestureKeyOf = (row, iso) => {
        const ippDigits = String(row["N° Dossier / IPP"] || "").replace(/\D/g, "");
        return [`${iso || row["Date"] || ""}|n:${normName(row["Identité Patient"])}`, /^80\d{8}$/.test(ippDigits) ? `${iso || row["Date"] || ""}|i:${ippDigits}` : ""].filter(Boolean);
      };
      for (const a of (appData.actes || [])) {
        if (!String(a["Identité Patient"] || "").trim() || String(a["Date"] || "").includes("SEMAINE")) continue;
        gestureKeyOf(a, parseFrDateToIso(a["Date"])).forEach(k => gestureKeys.add(k));
      }
      for (const b of (appData.Biopsies || [])) {
        if (!String(b["Identité Patient"] || "").trim() || String(b["Date"] || "").includes("SEMAINE")) continue;
        const iso = parseFrDateToIso(b["Date"]);
        const bKeys = gestureKeyOf(b, iso);
        if (bKeys.some(k => gestureKeys.has(k))) continue;
        bKeys.forEach(k => gestureKeys.add(k));
        const res = resolveEventWithPlanning(b["Médecin en charge"], b["Type d'acte / Consultation"], b["Lieu / Modalité"], iso, b["Horaire"], "biopsie", b["Instructions & Remarques"], b["Identité Patient"]);
        events.push({
          row: b._row || 0,
          category: "biopsie",
          badgeLabel: "Biopsie",
          isoDate: iso,
          dateStr: b["Date"],
          horaire: b["Horaire"] || "-",
          patient: b["Identité Patient"],
          ipp: b["N° Dossier / IPP"],
          medecin: res.medecin,
          title: b["Type d'acte / Consultation"],
          lieu: b["Lieu / Modalité"],
          remarques: b["Instructions & Remarques"],
          sheetMateriel: b["Matériel utilisé"] || "",
          sheetRemarquesSuivi: b["Remarques (Bloc)"] || b["Remarques & Suivi"] || "",
          sheetAnapath: b["Anatomopathologie"] || "",
          sheetSuiviCs: b["Suivi (CS de suivi)"] || "",
          isMine: res.isMine
        });
      }
      for (const c of (appData.Consultations || [])) {
        if (!String(c["Identité Patient"] || "").trim() || String(c["Date"] || "").includes("SEMAINE")) continue;
        const iso = parseFrDateToIso(c["Date"]);
        const isTele = String(c["Type d'acte / Consultation"] || "").toLowerCase().includes("télé");
        const res = resolveEventWithPlanning(c["Médecin en charge"], c["Type d'acte / Consultation"], c["Lieu / Modalité"], iso, c["Horaire"], "cs", c["Instructions & Remarques"], c["Identité Patient"]);
        events.push({
          row: c._row || 0,
          category: "cs",
          badgeLabel: isTele ? "Télécs" : "Consult",
          isoDate: iso,
          dateStr: c["Date"],
          horaire: c["Horaire"] || "-",
          patient: c["Identité Patient"],
          ipp: c["N° Dossier / IPP"],
          medecin: res.medecin,
          title: c["Type d'acte / Consultation"],
          lieu: c["Lieu / Modalité"],
          remarques: c["Instructions & Remarques"],
          sheetSuiviCs: c["Remarques de suivi"] || "",
          catActe: c["Catégorie d'acte"] || "",
          isMine: res.isMine
        });
      }
      for (const im of (appData.Imagerie_Anesthesie || [])) {
        if (!String(im["Identité Patient"] || "").trim() || String(im["Date"] || "").includes("SEMAINE")) continue;
        const iso = parseFrDateToIso(im["Date"]);
        const isAnesth = String(im["Type d'acte / Consultation"] || "").toLowerCase().includes("anesth") && !String(im["Type d'acte / Consultation"] || "").toLowerCase().includes("arthroscanner");
        const res = resolveEventWithPlanning(im["Médecin en charge"], im["Type d'acte / Consultation"], im["Lieu / Modalité"], iso, im["Horaire"], "img", im["Instructions & Remarques"], im["Identité Patient"]);
        events.push({
          category: "img",
          badgeLabel: isAnesth ? "CS Anesth" : "Imagerie",
          isoDate: iso,
          dateStr: im["Date"],
          horaire: im["Horaire"] || "-",
          patient: im["Identité Patient"],
          ipp: im["N° Dossier / IPP"],
          medecin: res.medecin,
          title: im["Type d'acte / Consultation"],
          lieu: im["Lieu / Modalité"],
          remarques: im["Instructions & Remarques"],
          isMine: res.isMine
        });
      }
      for (const rdv of PERSONAL_MAIL_RDVS) {
        const isMarieGarde = /marie\s*(parizot)?.*(garde|formation)|(garde|formation).*marie\s*(parizot)?/i.test(`${rdv.title || ""} ${rdv.patient || ""} ${rdv.remarques || ""}`);
        events.push({
          category: isMarieGarde ? "marie-garde" : "mail-rdv",
          badgeLabel: isMarieGarde ? "Marie" : "RDV / Libéral",
          isoDate: rdv.isoDate,
          dateStr: rdv.dateStr,
          horaire: rdv.horaire,
          patient: rdv.patient,
          ipp: "",
          medecin: rdv.medecin,
          title: rdv.title,
          lieu: rdv.lieu,
          url: rdv.url || "",
          remarques: rdv.remarques,
          isMine: true
        });
      }
      events.sort((x, y) => {
        const da = x.isoDate || "9999-99-99";
        const db = y.isoDate || "9999-99-99";
        if (da !== db) return da.localeCompare(db);
        return parseMinutes(x.horaire) - parseMinutes(y.horaire);
      });
      return events;
    }

    function filterEventsByScope(events) {
      if (agendaScope === "all") return events;
      return events.filter(e => e.isMine);
    }

    function parseMinutes(h) {
      const m = String(h || "").match(/(\\d{1,2})\\s*[h:]\\s*(\\d{0,2})/i);
      if (!m) return 9999;
      return parseInt(m[1], 10) * 60 + (m[2] ? parseInt(m[2], 10) : 0);
    }

    function normName(s) {
      return String(s || "")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\\u0300-\\u036f]/g, "")
        .replace(/\\b(?:mr|mme|mlle|madame|monsieur|dr|pr)\\.?(?=\\s|$)|\\bm\\.(?=\\s|$)/g, "")
        .replace(/[^a-z0-9]/g, "");
    }

    function findPatientMasterRecord(patientName, ipp) {
      const cleanIpp = String(ipp || "").replace(/[^0-9]/g, "");
      const nTarget = normName(patientName);
      for (const row of appData.Data) {
        const rIpp = String(row["N° Dossier / IPP"] || "").replace(/[^0-9]/g, "");
        const rName = normName(row["Identité Patient"]);
        if (cleanIpp && cleanIpp.length >= 7 && cleanIpp === rIpp) return row;
        if (nTarget && rName && (nTarget === rName || (nTarget.length >= 7 && rName.includes(nTarget)) || (rName.length >= 7 && nTarget.includes(rName)))) {
          return row;
        }
      }
      return null;
    }

    function detectAnticoagAlert(text) {
      // « hémostase normale », « sans anticoagulant », « ni AAP »… ne sont PAS une prise d'anticoagulant
      const t = String(text || "").replace(/(?:\\bsans|\\bpas\\s+d[e'’]|\\bni|\\baucune?)\\s+(?:traitement\\s+)?(?:anticoag\\w*|antiagr\\w*|aap|aod|avk)\\b/gi, " ");
      if (/eliquis|apixaban|plavix|clopidogrel|kard[eé]gic|aspirine|r[eé]situne|brilique|ticagrelor|efient|prasugrel|duoplavin|xarelto|rivaroxaban|lixiana|edoxaban|pradaxa|dabigatran|coumadine|warfarine|pr[eé]viscan|fluindione|sintrom|ac[eé]nocoumarol|lovenox|innohep|hbpm|calciparine|h[eé]parine|anticoag|\\bavk\\b|\\baod\\b|\\baap\\b/i.test(t)) {
        return t;
      }
      return null;
    }

    const ANTICOAG_PROCEDURES = {
      hanche: { label: "Infiltration / Ponction de la hanche", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      genou: { label: "Infiltration / Ponction / Viscosupplémentation du genou", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" }, note: "Si lavage articulaire : adaptation AOD (pas de prise la veille au soir ni le matin du geste)." },
      cheville_pied: { label: "Infiltration cheville / pied", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      epaule: { label: "Infiltration / Arthro-infiltration de l'épaule", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" }, note: "Si capsulodistension : adaptation AOD (pas de prise la veille au soir ni le matin du geste)." },
      coude: { label: "Infiltration du coude", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      poignet_main: { label: "Infiltration poignet / main", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      iap_lombaire: { label: "Infiltration articulaire postérieure (IAP) lombaire", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      epidurale_lombaire_basse: { label: "Infiltration épidurale / foraminale lombaire basse (L3-S1)", risk: "intermediaire", rules: { aspirine: "poursuite", autre_aap: "adaptation", bitherapie_aap: "adaptation", avk: "arret", aod: "adaptation", hbpm: "adaptation", hnf: "adaptation" } },
      epidurale_lombaire_haute: { label: "Infiltration épidurale lombaire haute (L1-L3) ou sur rachis opéré", risk: "eleve", rules: { aspirine: "poursuite", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      iap_cervicale: { label: "Infiltration cervicale (IAP cervicale) ou thoracique", risk: "eleve", rules: { aspirine: "poursuite", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      sacro_iliaque: { label: "Infiltration sacro-iliaque ou piriforme profond", risk: "eleve", rules: { aspirine: "poursuite", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      cimentoplastie_vertebrale: { label: "Cimentoplastie / Vertébroplastie / Kyphoplastie", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      sacroplastie: { label: "Sacroplastie / Cimentoplastie du bassin", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      vissage_bassin: { label: "Vissage percutané / Ostéosynthèse cimentée", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      biopsie_pm_superficielle: { label: "Biopsie des parties molles superficielles (sous-cutanée)", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      biopsie_pm_profonde: { label: "Biopsie des parties molles profondes (musculaire / rétro-péritonéale)", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      biopsie_synoviale: { label: "Biopsie synoviale percutanée", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      biopsie_osseuse: { label: "Biopsie osseuse ou disco-vertébrale (sous scanner)", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      rf_cryo_nerfs: { label: "Radiofréquence / Cryoneurolyse de nerfs superficiels (géniculés, Morton)", risk: "faible", rules: { aspirine: "poursuite", autre_aap: "poursuite", bitherapie_aap: "poursuite", avk: "poursuite", aod: "poursuite", hbpm: "adaptation", hnf: "adaptation" } },
      rf_cryo_profonde: { label: "Thermoablation (Radiofréquence / Cryothérapie) de tumeur profonde (osseuse ou PM)", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } },
      ect_sclerotherapie: { label: "Électrochimiothérapie (ECT) / Sclérothérapie percutanée", risk: "majeur", rules: { aspirine: "arret", autre_aap: "arret", bitherapie_aap: "arret", avk: "arret", aod: "arret", hbpm: "adaptation", hnf: "adaptation" } }
    };

    const ANTICOAG_MEDS = {
      eliquis: { label: "Eliquis® (Apixaban)", shortName: "Eliquis®", ruleKey: "aod", stopOffset: -3, adaptOffset: -1, resumeStopOffset: 2, resumeStopNote: "48h après le geste (préventif possible dès le lendemain)", resumeAdaptOffset: 0, resumeAdaptNote: "6h après le geste" },
      xarelto: { label: "Xarelto® (Rivaroxaban)", shortName: "Xarelto®", ruleKey: "aod", stopOffset: -3, adaptOffset: -1, resumeStopOffset: 2, resumeStopNote: "48h après le geste (préventif possible dès le lendemain)", resumeAdaptOffset: 0, resumeAdaptNote: "6h après le geste" },
      lixiana: { label: "Lixiana® (Edoxaban)", shortName: "Lixiana®", ruleKey: "aod", stopOffset: -3, adaptOffset: -1, resumeStopOffset: 2, resumeStopNote: "48h après le geste", resumeAdaptOffset: 0, resumeAdaptNote: "6h après le geste" },
      pradaxa: { label: "Pradaxa® (Dabigatran)", shortName: "Pradaxa®", ruleKey: "aod", stopOffset: -3, adaptOffset: -1, resumeStopOffset: 2, resumeStopNote: "48h après le geste (arrêt à J-5 si DFG < 50)", resumeAdaptOffset: 0, resumeAdaptNote: "6h après le geste" },
      aspirine: { label: "Kardégic® / Aspirine", shortName: "Kardégic® / Aspirine", ruleKey: "aspirine", stopOffset: -3, adaptOffset: 0, resumeStopOffset: 0, resumeStopNote: "6h après le geste", resumeAdaptOffset: 0, resumeAdaptNote: "sans interruption" },
      plavix: { label: "Plavix® (Clopidogrel)", shortName: "Plavix®", ruleKey: "autre_aap", stopOffset: -5, adaptOffset: -5, resumeStopOffset: 1, resumeStopNote: "le lendemain du geste", resumeAdaptOffset: 1, resumeAdaptNote: "le lendemain du geste (relais Aspirine possible pendant l'arrêt)" },
      brilique: { label: "Brilique® (Ticagrélor)", shortName: "Brilique®", ruleKey: "autre_aap", stopOffset: -5, adaptOffset: -5, resumeStopOffset: 1, resumeStopNote: "le lendemain du geste", resumeAdaptOffset: 1, resumeAdaptNote: "le lendemain du geste" },
      efient: { label: "Efient® (Prasugrel)", shortName: "Efient®", ruleKey: "autre_aap", stopOffset: -7, adaptOffset: -7, resumeStopOffset: 1, resumeStopNote: "le lendemain du geste", resumeAdaptOffset: 1, resumeAdaptNote: "le lendemain du geste" },
      coumadine: { label: "Coumadine® (Warfarine)", shortName: "Coumadine®", ruleKey: "avk", stopOffset: -6, adaptOffset: 0, resumeStopOffset: 1, resumeStopNote: "le lendemain du geste", bioNote: "Contrôle INR la veille ou le matin du geste (objectif ≤ 1,5)." },
      previscan: { label: "Préviscan® (Fluindione)", shortName: "Préviscan®", ruleKey: "avk", stopOffset: -5, adaptOffset: 0, resumeStopOffset: 1, resumeStopNote: "le lendemain du geste", bioNote: "Contrôle INR la veille ou le matin du geste (objectif ≤ 1,5)." },
      sintrom: { label: "Sintrom® (Acénocoumarol)", shortName: "Sintrom®", ruleKey: "avk", stopOffset: -4, adaptOffset: 0, resumeStopOffset: 1, resumeStopNote: "le lendemain du geste", bioNote: "Contrôle INR la veille ou le matin du geste (objectif ≤ 1,5)." },
      lovenox: { label: "Lovenox® / Innohep® (HBPM)", shortName: "Lovenox®", ruleKey: "hbpm", stopOffset: -1, adaptOffset: -1, resumeStopOffset: 0, resumeStopNote: "6h après le geste (dose préventive, curative à 48h)", resumeAdaptOffset: 0, resumeAdaptNote: "6h après le geste" }
    };

    function inferAnticoagProcId(ev, extraContext = "") {
      const ctx = `${ev?.title || ""} ${ev?.remarques || ""} ${ev?.catActe || ""} ${extraContext}`.toLowerCase();
      if (/sacroplastie/i.test(ctx)) return "sacroplastie";
      if (/vissage|ost[eé]osynth/i.test(ctx)) return "vissage_bassin";
      if (/cimento|vert[eé]broplastie|kyphoplastie/i.test(ctx)) return "cimentoplastie_vertebrale";
      if (/\\bect\\b|[eé]lectrochimio|scl[eé]roth/i.test(ctx)) return "ect_sclerotherapie";
      if (/morton|g[eé]nicul|rfna|nerf\\s+superficiel|f[eé]moro-cutan/i.test(ctx)) return "rf_cryo_nerfs";
      if (/cryo|radiofr[eé]quence|thermoablation|\\brf\\b|ost[eé]ome\\s+ost[eé]o|chondroblastome|desmo[iï]de|nodule|schwannome/i.test(ctx)) return "rf_cryo_profonde";
      if (/biopsie\\s+synoviale/i.test(ctx)) return "biopsie_synoviale";
      if (/biopsie\\s+(osseuse|vert[eé]brale|disco|sacrum|bassin|f[eé]mur|tibia|hum[eé]rus|rachis|c[oô]te|sternum)/i.test(ctx)) return "biopsie_osseuse";
      if (/biopsie|ponction-biopsie/i.test(ctx) || ev?.category === "biopsie") {
        if (/superficiel|sous-cutan/i.test(ctx)) return "biopsie_pm_superficielle";
        if (/os|genou|hanche\\s+os|vert[eé]br|sacr|iliaque|f[eé]mur|tibia|p[eé]ron[eé]|clavicule|scapula/i.test(ctx) && !/parties\\s+molles|masse|[eé]cho/i.test(ctx)) return "biopsie_osseuse";
        return "biopsie_pm_profonde";
      }
      if (/sacro-iliaque|piriforme/i.test(ctx)) return "sacro_iliaque";
      if (/cervical|thoracique/i.test(ctx) && /infiltration|iap|foraminal/i.test(ctx)) return "iap_cervicale";
      if (/[eé]pidural|foraminal|hiatus/i.test(ctx)) {
        if (/l1|l2|op[eé]r[eé]/i.test(ctx)) return "epidurale_lombaire_haute";
        return "epidurale_lombaire_basse";
      }
      if (/iap|articulaire\\s+post[eé]rieure/i.test(ctx)) return "iap_lombaire";
      if (/épaule|epaule|acromio|gl[eé]no|capsulodistension/i.test(ctx)) return "epaule";
      if (/hanche|coxo|psoas/i.test(ctx)) return "hanche";
      if (/genou|f[eé]moro-patellaire|ménisc|baker/i.test(ctx)) return "genou";
      if (/cheville|pied|talo|tarse|apon[eé]vros/i.test(ctx)) return "cheville_pied";
      if (/coude|[eé]picondyl/i.test(ctx)) return "coude";
      if (/poignet|main|canal\\s+carpien|de\\s+quervain|doigt/i.test(ctx)) return "poignet_main";
      return "biopsie_osseuse";
    }

    function inferAnticoagMedsFromText(text) {
      const t = String(text || "");
      const found = [];
      if (/plavix|clopidogrel/i.test(t)) found.push("plavix");
      if (/brilique|ticagrelor/i.test(t)) found.push("brilique");
      if (/efient|prasugrel/i.test(t)) found.push("efient");
      if (/kard[eé]gic|aspirine|r[eé]situne|aspegic/i.test(t)) found.push("aspirine");
      if (/eliquis|apixaban/i.test(t)) found.push("eliquis");
      if (/xarelto|rivaroxaban/i.test(t)) found.push("xarelto");
      if (/lixiana|edoxaban/i.test(t)) found.push("lixiana");
      if (/pradaxa|dabigatran/i.test(t)) found.push("pradaxa");
      if (/coumadine|warfarine/i.test(t)) found.push("coumadine");
      if (/pr[eé]viscan|fluindione/i.test(t)) found.push("previscan");
      if (/sintrom|ac[eé]nocoumarol/i.test(t)) found.push("sintrom");
      if (/lovenox|innohep|hbpm|[eé]noxaparine|tinzaparine|calciparine|h[eé]parine/i.test(t)) found.push("lovenox");
      return found.length ? found : ["eliquis"];
    }

    function addDaysIso(isoDate, deltaDays) {
      if (!isoDate || !/^\\d{4}-\\d{2}-\\d{2}$/.test(isoDate)) return null;
      const [y, m, d] = isoDate.split("-").map(Number);
      return new Date(y, m - 1, d + deltaDays);
    }

    function formatAnticoagShortDate(dt) {
      if (!dt) return "";
      return dt.toLocaleDateString("fr-FR", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric" });
    }

    function buildAnticoagProtocolTextForEvent(ev, medOverride = null) {
      const master = findPatientMasterRecord(ev?.patient, ev?.ipp) || {};
      const allEvs = getAllTimedEvents().filter(e => {
        if (e.category === "mail-rdv") return false;
        const mIpp = String(ev?.ipp || "").replace(/[^0-9]/g, "");
        const eIpp = String(e.ipp || "").replace(/[^0-9]/g, "");
        if (mIpp && mIpp.length >= 7 && mIpp === eIpp) return true;
        return normName(e.patient) === normName(ev?.patient);
      });
      const gestureEv = (ev && (ev.category === "acte" || ev.category === "biopsie") && ev.isoDate)
        ? ev
        : (allEvs.find(e => (e.category === "acte" || e.category === "biopsie") && e.isoDate) || ev || {});

      const combinedNotes = `${ev?.remarques || ""} ${gestureEv?.remarques || ""} ${master["Coordonnées / DDN"] || ""} ${master["Instructions & Remarques Cliniques"] || ""} ${master["Type d'Intervention / Suivi"] || ""}`;
      const procId = inferAnticoagProcId(gestureEv, combinedNotes);
      const proc = ANTICOAG_PROCEDURES[procId] || ANTICOAG_PROCEDURES.biopsie_osseuse;
      const meds = medOverride ? [medOverride] : inferAnticoagMedsFromText(combinedNotes);
      const isoJ0 = gestureEv?.isoDate || ev?.isoDate || "";
      const dtJ0 = addDaysIso(isoJ0, 0);
      const j0Str = dtJ0 ? formatAnticoagShortDate(dtJ0) : (gestureEv?.dateStr || ev?.dateStr || "date du geste");
      const gesteTitle = gestureEv?.title || master["Type d'Intervention / Suivi"] || proc.label;
      const medNames = meds.map(m => (ANTICOAG_MEDS[m] || ANTICOAG_MEDS.eliquis).shortName).join(" + ");

      const lines = [
        `Consignes ${medNames} — ${gesteTitle} (${j0Str}) :`
      ];

      meds.forEach(mId => {
        const med = ANTICOAG_MEDS[mId] || ANTICOAG_MEDS.eliquis;
        const action = proc.rules[med.ruleKey] || "arret";
        const prefix = meds.length > 1 ? `[${med.shortName}] ` : "";

        if (action === "poursuite") {
          lines.push(`• ${prefix}Pas d'arrêt : poursuivre ${med.shortName} normalement (y compris le jour du geste).`);
        } else if (action === "adaptation") {
          const dtLast = addDaysIso(isoJ0, med.adaptOffset);
          const lastStr = dtLast ? formatAnticoagShortDate(dtLast) : `J${med.adaptOffset}`;
          const dtRes = addDaysIso(isoJ0, med.resumeAdaptOffset);
          const resStr = dtRes ? formatAnticoagShortDate(dtRes) : "après le geste";
          if (med.ruleKey === "hbpm") {
            lines.push(`• ${prefix}Arrêt 24h avant : dernière injection le ${lastStr} au matin (pas d'injection la veille au soir ni le matin du geste).`);
          } else {
            lines.push(`• ${prefix}Suspension : dernière prise le ${lastStr} (pas de prise la veille au soir ni le matin du geste).`);
          }
          lines.push(`• ${prefix}Reprise : le ${resStr} (${med.resumeAdaptNote}).`);
        } else {
          const dtLast = addDaysIso(isoJ0, med.stopOffset);
          const lastStr = dtLast ? formatAnticoagShortDate(dtLast) : `J${med.stopOffset}`;
          const dtNoStart = addDaysIso(isoJ0, med.stopOffset + 1);
          const noStartStr = dtNoStart ? formatAnticoagShortDate(dtNoStart) : `J${med.stopOffset + 1}`;
          const dtRes = addDaysIso(isoJ0, med.resumeStopOffset);
          const resStr = dtRes ? formatAnticoagShortDate(dtRes) : `J+${med.resumeStopOffset}`;
          const sansRelais = med.ruleKey === "aod" ? ", sans relais HBPM" : "";
          lines.push(`• ${prefix}Arrêt : dernière prise le ${lastStr} (aucune prise du ${noStartStr} au ${j0Str} inclus${sansRelais}).`);
          lines.push(`• ${prefix}Reprise : le ${resStr} (${med.resumeStopNote}).`);
          if (med.bioNote) lines.push(`• ${prefix}${med.bioNote}`);
        }
      });

      return lines.join("\\n");
    }

    function copyPatientAnticoag(encodedEvMeta, btnEl, clickEv, medOverride = null) {
      if (clickEv) clickEv.stopPropagation();
      let ev = {};
      try { ev = JSON.parse(decodeURIComponent(encodedEvMeta)); } catch (_) {}
      const text = buildAnticoagProtocolTextForEvent(ev, medOverride);
      copyToClipboardText(text);
      if (btnEl) {
        const orig = btnEl.innerHTML;
        btnEl.innerHTML = "✅ Copié !";
        setTimeout(() => { btnEl.innerHTML = orig; }, 1500);
      }
    }

    // Copie compatible Orbis (Windows / Citrix) : sauts de ligne CRLF + version HTML (paragraphes conservés au collage)
    function clipboardCrlf(text) {
      return String(text || "").replace(/(?:\\\\r)?\\\\n/g, "\\n").replace(/\\r\\n?/g, "\\n").replace(/\\n/g, "\\r\\n");
    }
    function clipboardHtml(text) {
      const esc = String(text || "").replace(/(?:\\\\r)?\\\\n/g, "\\n").replace(/\\r\\n?/g, "\\n")
        .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      return '<div style="font-family:Arial,sans-serif;font-size:11pt;">' + esc.replace(/\\n/g, "<br>") + "</div>";
    }
    function writeClipboardRich(text) {
      const plain = clipboardCrlf(text);
      try {
        if (navigator.clipboard && navigator.clipboard.write && typeof ClipboardItem !== "undefined") {
          const item = new ClipboardItem({
            "text/plain": new Blob([plain], { type: "text/plain" }),
            "text/html": new Blob([clipboardHtml(text)], { type: "text/html" })
          });
          return navigator.clipboard.write([item]).catch(() => navigator.clipboard.writeText(plain));
        }
      } catch (_) {}
      if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(plain);
      return Promise.reject(new Error("no clipboard"));
    }
    function copyToClipboardText(text) {
      writeClipboardRich(text).catch(() => fallbackCopyText(clipboardCrlf(text)));
    }

    // 💊 Ordonnance d'antalgiques type post-geste (Paracétamol + Kétoprofène + Mopral + Izalgi)
    function buildOrdonnanceAntalgiquesText(ev) {
      const today = new Date();
      const dd = String(today.getDate()).padStart(2, "0");
      const mm = String(today.getMonth() + 1).padStart(2, "0");
      const master = findPatientMasterRecord(ev.patient, ev.ipp);
      const notes = `${ev.remarques || ""} ${master ? (master["Coordonnées / DDN"] || "") + " " + (master["Instructions & Remarques Cliniques"] || "") : ""}`;
      const anticoag = detectAnticoagAlert(notes);
      const lines = [
        "ORDONNANCE",
        `Paris, le ${dd}/${mm}/${today.getFullYear()}`,
        `Patient(e) : ${ev.patient || ""}`,
        "",
        "1) PARACÉTAMOL 1 g : 1 comprimé toutes les 6 heures si douleur (maximum 4 prises par jour). Pendant 7 jours.",
        "",
        "2) KÉTOPROFÈNE LP 100 mg : 1 comprimé matin et soir, au milieu du repas. Pendant 5 jours.",
        "",
        "3) MOPRAL (oméprazole) 20 mg : 1 gélule le soir, pendant toute la durée du kétoprofène (5 jours).",
        "",
        "4) IZALGI 500 mg/25 mg (paracétamol/opium) : 1 à 2 gélules si douleur non soulagée, en remplacement d'une prise de paracétamol, à 6 heures d'intervalle minimum (maximum 4 prises par jour). Pendant 5 jours.",
        "",
        "Ne pas dépasser 4 g de paracétamol par jour au total (Izalgi contient 500 mg de paracétamol par gélule).",
        "QSP 7 jours. Non renouvelable.",
        "",
        "Dr Thomas Lefevre",
        "Service de Radiologie B — Hôpital Cochin (AP-HP)"
      ];
      if (anticoag) {
        lines.splice(4, 0, `⚠️ À vérifier : traitement anticoagulant/antiagrégant signalé — kétoprofène (AINS) à discuter.`, "");
      }
      return lines.join("\\n");
    }

    function copyPatientOrdonnance(encodedEvMeta, btnEl, clickEv) {
      if (clickEv) clickEv.stopPropagation();
      let ev = {};
      try { ev = JSON.parse(decodeURIComponent(encodedEvMeta)); } catch (_) {}
      copyToClipboardText(buildOrdonnanceAntalgiquesText(ev));
      if (btnEl) {
        const orig = btnEl.innerHTML;
        btnEl.innerHTML = "✅ Ordonnance copiée";
        setTimeout(() => { btnEl.innerHTML = orig; }, 1500);
      }
    }

    // 🏃 Ordonnance de kinésithérapie : bouton affiché dès que le CR / les notes de la consultation parlent de kiné.
    function kineSourceText(ev) {
      let sEntry = {};
      try { sEntry = getSuiviEntry(ev) || {}; } catch (_) {}
      let dicte = "";
      try { dicte = findDictatedConsultationCr(ev, "suivi", sEntry) || findDictatedConsultationCr(ev, "preop", sEntry) || ""; } catch (_) {}
      return `${ev.title || ""} ${ev.remarques || ""} ${sEntry.suivi_cs || ""} ${dicte}`;
    }
    function needsKineOrdonnance(ev) {
      return /kin[ée]sith[ée]rap|\\bkin[ée]\\b|r[ée][ée]ducation/i.test(kineSourceText(ev));
    }
    function buildKineOrdonnanceText(ev) {
      const today = new Date();
      const dd = String(today.getDate()).padStart(2, "0");
      const mm = String(today.getMonth() + 1).padStart(2, "0");
      const src = kineSourceText(ev).replace(/\\s+/g, " ");
      const mSeances = src.match(/(\\d{1,2})\\s*s[ée]ances/i);
      const nb = mSeances ? mSeances[1] : "10";
      const mObj = src.match(/kin[ée]sith[ée]rapie\\s+(?:de|pour(?: un| une| le| la)?)\\s+([^.;,()]{6,80})/i);
      let objectif = mObj ? mObj[1].replace(/\\s+(renouvelables?|adress[ée]e?|envoy[ée]e?).*$/i, "").trim() : "";
      const zones = "coude|[ée]paule|genou|hanche|cheville|pied|poignet|main|avant-bras|bras|cuisse|jambe|rachis(?: cervical| dorsal| lombaire)?|dos";
      const zoneHits = [...src.matchAll(new RegExp(`\\\\b(?:du|de la|de l['’]|des)\\\\s*(${zones})(?:\\\\s+(gauche|droite?))?`, "gi"))];
      const mZone = zoneHits.find(m => m[2]) || zoneHits[0] || null;
      const zone = mZone ? `${mZone[1]}${mZone[2] ? " " + mZone[2] : ""}`.toLowerCase() : "";
      if (!objectif) {
        objectif = /raideur|amplitude|flexion|extension|mobilit/i.test(src)
          ? `mobilisation et récupération des amplitudes articulaires${zone ? " (" + zone + ")" : ""}`
          : `renforcement musculaire et rééducation fonctionnelle${zone ? " (" + zone + ")" : ""}`;
      }
      return [
        "ORDONNANCE",
        `Paris, le ${dd}/${mm}/${today.getFullYear()}`,
        `Patient(e) : ${ev.patient || ""}`,
        "",
        `Faire pratiquer par un masseur-kinésithérapeute ${nb} séances de rééducation : ${objectif}.`,
        "Séances à domicile ou au cabinet, 2 à 3 fois par semaine. À renouveler selon l'évolution.",
        "",
        "Dr Thomas Lefevre",
        "Service de Radiologie B — Hôpital Cochin (AP-HP)"
      ].join("\\n");
    }
    function copyPatientKine(encodedEvMeta, btnEl, clickEv) {
      if (clickEv) clickEv.stopPropagation();
      let ev = {};
      try { ev = JSON.parse(decodeURIComponent(encodedEvMeta)); } catch (_) {}
      copyToClipboardText(buildKineOrdonnanceText(ev));
      if (btnEl) {
        const orig = btnEl.innerHTML;
        btnEl.innerHTML = "✅ Ordonnance kiné copiée";
        setTimeout(() => { btnEl.innerHTML = orig; }, 1500);
      }
    }

    // 💉 Ordonnance Bléomycine pour électrochimiothérapie (ECT) + mail à la pharmacie Cochin
    // Circuit validé par @MP / Dr M-L. Brandely-Piat (pharmacie) : 15 mg/m² IV, SC plafonnée à 2 m² (max 30 mg),
    // préparation le jour même (pas la veille) → seringue prête vers 9h00-9h30.
    function isEctEvent(ev) {
      const t = `${ev.title || ""} ${ev.remarques || ""} ${ev.catActe || ""}`;
      return /[ée]lectro[\\s-]*chimio|\\bECT\\b|bl[ée]omycine|\\bbl[ée]o\\b/i.test(t);
    }

    function buildBleoEctText(ev, poids, taille) {
      const master = findPatientMasterRecord(ev.patient, ev.ipp);
      const notes = `${ev.remarques || ""} ${master ? (master["Coordonnées / DDN"] || "") + " " + (master["Instructions & Remarques Cliniques"] || "") : ""}`;
      const ddnM = notes.match(/\\b(\\d{2}\\/\\d{2}\\/\\d{4})\\b/);
      const sc = 0.007184 * Math.pow(poids, 0.425) * Math.pow(taille, 0.725); // Du Bois (identique à Orbis)
      const scRetenue = Math.min(sc, 2);
      const dose = Math.round(scRetenue * 15 * 10) / 10;
      const dateGeste = ev.dateStr || ev.isoDate || "[date]";
      const pharmaEntry = (typeof COCHIN_ANNUAIRE !== "undefined" ? COCHIN_ANNUAIRE : []).find(x => x && x.id === "tel-pharmacie");
      const pharmaMails = String((pharmaEntry && pharmaEntry.email) || "").split("/").map(x => x.trim().replace("[at]", "@")).filter(Boolean);
      const ipp = ev.ipp && /^80\\d{8}$/.test(String(ev.ipp)) ? ev.ipp : "[IPP]";
      return [
        "=== 1) ORDONNANCE ORBIS (ordonnance bizone — partie ALD) ===",
        `BLEOMYCINE IV 15mg/m2 soit ${String(dose).replace(".", ",")} mg`,
        `(poids ${poids}kg taille ${taille}cm — SC ${sc.toFixed(2).replace(".", ",")} m²${sc > 2 ? " plafonnée à 2 m² par le logiciel de la pharmacie" : ""})`,
        "→ Valider électroniquement sur Orbis puis exporter en PDF (patient suivi hors Cochin : l'oncologue référent ne peut pas prescrire).",
        "",
        "=== 2) MAIL À LA PHARMACIE (PDF en PJ) ===",
        `À : ${pharmaMails[0] || "Dr M-L. Brandely-Piat (Pharmacie Cochin)"}`,
        `Cc : ${pharmaMails[1] || "Dr C. Boisseillier"} ; Dr M-P. Talabard`,
        `Objet : Bléomycine pour ECT le ${dateGeste}`,
        "",
        "Bonjour Madame,",
        "",
        `Voici ci-joint une ordonnance de bléomycine pour une électrochimiothérapie prévue le ${dateGeste} au scanner Achard (en fin de matinée / pas en début de programme).`,
        "",
        `Il s'agit de ${ev.patient || "[patient]"}${ddnM ? `, né(e) le ${ddnM[1]}` : ""} — IPP ${ipp} (${poids} kg, ${taille} cm).`,
        "",
        "Est-ce que c'est bon pour vous ?",
        "",
        "Merci, bien à vous,",
        "Dr Thomas Lefevre",
        "Service de Radiologie B — Hôpital Cochin",
        "",
        "⚠️ Rappels : préparation impossible la veille (seringue prête ~9h00-9h30) → ne pas mettre l'ECT en 1er au programme ; injection IV puis impulsions 8 min après. Si report du geste : prévenir la pharmacie (pas besoin de refaire l'ordonnance)."
      ].join("\\n");
    }

    function copyPatientBleoEct(encodedEvMeta, btnEl, clickEv) {
      if (clickEv) clickEv.stopPropagation();
      let ev = {};
      try { ev = JSON.parse(decodeURIComponent(encodedEvMeta)); } catch (_) {}
      const master = findPatientMasterRecord(ev.patient, ev.ipp);
      const notes = `${ev.remarques || ""} ${master ? (master["Coordonnées / DDN"] || "") + " " + (master["Instructions & Remarques Cliniques"] || "") : ""}`;
      const pM = notes.match(/(\\d{2,3}(?:[.,]\\d)?)\\s*kg/i);
      const tM = notes.match(/(1[2-9]\\d|2[0-2]\\d)\\s*cm/i) || notes.match(/\\b(1[.,]\\d{2})\\s*m\\b/i);
      const pIn = prompt("Poids du patient (kg) :", pM ? pM[1].replace(",", ".") : "");
      if (pIn === null) return;
      const tIn = prompt("Taille du patient (cm) :", tM ? (tM[1].includes(".") || tM[1].includes(",") ? String(Math.round(parseFloat(tM[1].replace(",", ".")) * 100)) : tM[1]) : "");
      if (tIn === null) return;
      const poids = parseFloat(String(pIn).replace(",", "."));
      const taille = parseFloat(String(tIn).replace(",", "."));
      if (!(poids > 20 && poids < 250 && taille > 100 && taille < 230)) { alert("Poids ou taille invalide."); return; }
      copyToClipboardText(buildBleoEctText(ev, poids, taille));
      if (btnEl) {
        const orig = btnEl.innerHTML;
        btnEl.innerHTML = "✅ Ordonnance + mail copiés";
        setTimeout(() => { btnEl.innerHTML = orig; }, 1800);
      }
    }

    function formatShortDoc(medStr) {
      const s = String(medStr || "");
      if (!s) return "";
      const codes = [];
      if (/lefevre|lefèvre|\btl\b/i.test(s)) codes.push("TL");
      if (/talabard|\bmp\b|\bmpt\b/i.test(s)) codes.push("MP");
      if (/monnier|\bhm\b/i.test(s)) codes.push("HM");
      if (/hamadouche|\bmh\b/i.test(s)) codes.push("MH");
      if (/laporte|\bal\b/i.test(s)) codes.push("AL");
      if (/costea|\bac\b/i.test(s)) codes.push("AC");
      if (/lusi|\bsl\b/i.test(s)) codes.push("SL");
      if (/allel|\bya\b/i.test(s)) codes.push("YA");
      if (/feydy/i.test(s)) codes.push("Feydy");
      if (/drap[eé]/i.test(s)) codes.push("Drapé");
      if (/yang/i.test(s)) codes.push("Yang");
      if (/moutounet/i.test(s)) codes.push("Moutounet");
      if (/mihoubi|\bmd\b/i.test(s)) codes.push("Mihoubi");
      if (/seror/i.test(s)) codes.push("Seror");
      if (/rubini/i.test(s)) codes.push("Rubini");
      if (/th[eé]venin/i.test(s)) codes.push("Thévenin");
      if (/hammoud/i.test(s)) codes.push("Hammoud");
      if (/anesth/i.test(s)) codes.push("Anesth");
      if (codes.length > 0) return codes.join(" / ");
      return s.replace(/\(.*?\)/g, "").replace(/\b(Dr|Pr)\s+/gi, "").trim();
    }

    function formatShortLieu(ev) {
      const l = String(ev.lieu || "").trim();
      const lLow = l.toLowerCase();
      const tLow = String(ev.title || "").toLowerCase();
      // Pour les consultations : toujours au même endroit (ou en visio déjà indiqué par le badge Télécs), donc pas de répétition
      if (ev.category === "cs") {
        if (lLow.includes("écho") || lLow.includes("echo") || tLow.includes("écho") || tLow.includes("echo")) return "Écho";
        return "";
      }
      if (ev.badgeLabel === "CS Anesth") return "";
      if (lLow.includes("irm") || tLow.includes("irm")) return "IRM";
      if (lLow.includes("écho") || lLow.includes("echo") || tLow.includes("écho") || tLow.includes("echo")) return "Écho";
      if (lLow.includes("geste") || lLow.includes("scopie") || tLow.includes("arthroscanner")) return "Salle Gestes";
      if (lLow.includes("allura")) return "Allura";
      if (lLow.includes("achard") || lLow.includes("tdm 1") || lLow.includes("scanner")) return "TDM 1";
      if (lLow.includes("visio") || lLow.includes("distance") || lLow.includes("ollier / cs") || lLow.includes("albarran")) return "";
      return l;
    }

    const openBlocNoteIds = new Set();

    // SKILL RÉDACTION COMPTES RENDUS RI (MODE 1 PRÉOPÉRATOIRE & MODE 2 SUIVI — FIDÉLITÉ STRICTE, ZÉRO HALLUCINATION)
    // Données patients : chargées UNIQUEMENT depuis l'API authentifiée (personal_data.json -> patient_crs).
    let PREBUILT_PATIENT_CRS = {};

    function resolvePatientIpp(patientName, rawIpp, masterObj, prebuiltObj) {
      const candidates = [
        rawIpp,
        prebuiltObj && prebuiltObj.ipp,
        masterObj && masterObj["N° Dossier / IPP"]
      ];
      for (const c of candidates) {
        const clean = String(c || "").replace(/[^0-9]/g, "");
        if (clean.length >= 7) return clean;
      }
      const pNorm = normName(patientName);
      if (pNorm && typeof appData === "object" && appData) {
        const tabs = ["Data", "Consultations", "Imagerie_Anesthesie", "actes", "Biopsies"];
        for (const t of tabs) {
          const rows = appData[t] || [];
          for (const r of rows) {
            const rPat = r["Identité Patient"] || r["Patient"] || "";
            if (normName(rPat) === pNorm) {
              const rIpp = String(r["N° Dossier / IPP"] || r["IPP"] || "").replace(/[^0-9]/g, "");
              if (rIpp.length >= 7) return rIpp;
            }
          }
        }
      }
      return "";
    }

    // « dans un contexte de » + élision (d'un, du, des, d'…)
    function ctxDe(t) {
      t = String(t || "").trim();
      if (/^(un|une)\\b/i.test(t)) return "d'" + t;
      if (/^le\\b/i.test(t)) return "du" + t.slice(2);
      if (/^les\\b/i.test(t)) return "des" + t.slice(3);
      if (/^l'/i.test(t)) return "de " + t;
      if (/^[aeiouhéèêàâîôûœ]/i.test(t)) return "d'" + t;
      return "de " + t;
    }

    function inferPatientCrProfile(ev) {
      const pNorm = normName(ev.patient);
      const master = findPatientMasterRecord(ev.patient, ev.ipp) || {};
      const prebuilt = PREBUILT_PATIENT_CRS[pNorm] || null;
      const ippStr = resolvePatientIpp(ev.patient, ev.ipp, master, prebuilt);
      const coord = String(master["Coordonnées / DDN"] || "");
      const rem = String(master["Instructions & Remarques Cliniques"] || ev.remarques || "");
      const ddnMatchGlobal = (coord + " " + rem).match(/(\\d{2})\\/(\\d{2})\\/(\\d{4})/);
      const ddnStr = ddnMatchGlobal ? `${ddnMatchGlobal[1]}/${ddnMatchGlobal[2]}/${ddnMatchGlobal[3]}` : "";
      if (prebuilt && !ev.__noPrebuilt) {
        // Fiche pré-remplie (ORBIS/PACS ou saisie manuelle) superposée au profil par défaut : un champ absent ne donne jamais « undefined ».
        const base = inferPatientCrProfile(Object.assign({}, ev, { __noPrebuilt: true }));
        return Object.assign(
          {},
          base,
          prebuilt,
          ddnStr && !prebuilt.ddn ? { ddn: ddnStr } : {},
          ippStr ? { ipp: ippStr } : {}
        );
      }
      const rawName = String(master["Identité Patient"] || ev.patient || "[Nom, Prénom à préciser]").trim();
      const isFem = /\\b(mme|mlle|madame|mademoiselle)\\b/i.test(rawName) || /\\b(née le|patiente|adressée|hospitalisée|informée)\\b/i.test(String(master["Coordonnées / DDN"] || "") + " " + String(master["Instructions & Remarques Cliniques"] || "") + " " + String(ev.remarques || "")) || /\\b(sophie|helene|hélène|valerie|valérie|joceline|faiza|paule|reem|laurence|corinne|marie|cécile|cecile|micheline|naima|julienne|maud|sandra|toscane|catherine|florence|nathalie|kawthar|amandine|deborah|katia|marina|samira|isabelle)\\b/i.test(rawName);
      let civiliteNom = rawName;
      if (!/^(m\\.|mr|mme|mlle)\\b/i.test(civiliteNom)) {
        civiliteNom = (isFem ? "Mme " : "M. ") + civiliteNom;
      } else {
        civiliteNom = civiliteNom.replace(/^mr\\b/i, "M.");
      }

      const interv = String(master["Type d'Intervention / Suivi"] || ev.title || "[geste à préciser]");

      let age = "[À préciser]";
      const ageMatch = (coord + " " + rem).match(/\\b(\\d{1,3})\\s*ans\\b/i);
      if (ageMatch) {
        age = ageMatch[1];
      } else if (ddnMatchGlobal) {
        const bYear = parseInt(ddnMatchGlobal[3], 10);
        const bMonth = parseInt(ddnMatchGlobal[2], 10);
        const bDay = parseInt(ddnMatchGlobal[1], 10);
        let calcAge = 2026 - bYear;
        if (11 < bMonth || (11 === bMonth && 9 < bDay)) calcAge--;
        if (calcAge > 0 && calcAge < 120) age = String(calcAge);
      }

      const isSuiviDefault = /suivi|post[\\s\\-]|contrôle|récidive/i.test(interv + " " + String(ev.title || ""));
      const cleanInterv = (interv && interv !== "-")
        ? interv.replace(/\\s*\\(Geste\\s*\\d+\\/\\d+[^)]*\\)/gi, "").trim()
        : "[<geste à préciser>]";
      const docMatch = rem.match(/adressé[e]?\\s+par\\s+(?:le\\s+)?((?:Pr|Dr|Docteur|Professeur)\\.?\\s+(?:[A-ZÉÈÊËÀÂÎÏÔÙÛÇ][a-zéèêëàâîïôùûç\\-]*\\.?\\s*)+(?:(?:&|et)\\s*(?:Pr|Dr|Docteur|Professeur)\\.?\\s+(?:[A-ZÉÈÊËÀÂÎÏÔÙÛÇ][a-zéèêëàâîïôùûç\\-]*\\.?\\s*)+)?)/i);
      const refDocStr = docMatch ? `un suivi spécialisé (adressé${isFem ? "e" : ""} par ${docMatch[1].trim()})` : "[<terrain / antécédents pertinents à préciser>]";
      const isMortonGeneric = /morton/i.test(interv + " " + rem + " " + String(ev.title || ""));
      return {
        civiliteNom,
        fem: isFem,
        ipp: ippStr,
        age: age === "[À préciser]" ? "[<âge>]" : age,
        ddn: ddnStr,
        defaultMode: isSuiviDefault ? "suivi" : "preop",
        motif: isMortonGeneric ? "un névrome de Morton du 3ème espace [<du pied droit / gauche>]" : "[<lésion / motif clinique et imagerie à préciser>]",
        terrain: isMortonGeneric ? "un échec de prise en charge médicale bien conduite par semelles orthopédiques et infiltration" : refDocStr,
        arguments: isMortonGeneric ? "la persistance de douleurs invalidantes malgré le traitement médical" : "[<arguments cliniques et paracliniques à préciser>]",
        gesteRetenu: isMortonGeneric ? "cryothérapie du névrome de Morton en deuxième intention sous anesthésie locale" : cleanInterv,
        objectifs: /biopsie/i.test(cleanInterv) ? "diagnostique" : "antalgique et thérapeutique",
        principesNom: cleanInterv,
        benefices: /biopsie/i.test(cleanInterv) ? "caractérisation histologique précise" : "soulagement douloureux et de contrôle local",
        risques: isMortonGeneric
          ? "les risques d'hématome, d'infection, d'hypoesthésie interdigitale et de fracture de fatigue des têtes métatarsiennes (complication dont le risque peut être limité par le respect d'un repos relatif et l'absence stricte de sport à impact pendant les six semaines suivant l'intervention)"
          : "les risques hémorragique, infectieux, neurologique et d'échec ou de récidive",
        terrainSuivi: "[<pathologie / lésion suivie à préciser>]",
        gesteRealise: cleanInterv,
        indicationInitiale: "[<indication initiale à préciser>]",
        detailsProcedure: cleanInterv
      };
    }

    function getDefaultCrModeForCard(ev, prof) {
      const todayIso = dateToIso(new Date());
      if (currentTab === "suivi" && suiviFilter === "done") return "cro";
      if (currentTab === "suivi" && suiviFilter === "cs_suivi") return "suivi";
      if (currentTab === "activite" && activiteSub === "done" && (activiteMode === "acte" || activiteMode === "biopsie")) return "cro";
      // Consultation réalisée : « Suivi » seulement si c'est une consultation de suivi ; une 1re consultation (bilan pré-geste) reste en « Pré-op ».
      if (currentTab === "activite" && activiteSub === "done" && activiteMode === "cs") {
        if (/suivi|post[\\s\\-]|contr[ôo]le/i.test(String(ev.title || "") + " " + String(ev.catActe || ""))) return "suivi";
        return prof.defaultMode || "preop";
      }
      if (ev.isoDate && ev.isoDate === todayIso && (ev.category === "acte" || ev.category === "biopsie")) return "cro";
      if (ev.isoDate && ev.isoDate < todayIso && (ev.category === "acte" || ev.category === "biopsie")) return "crh";
      if (/suivi/i.test(String(ev.title || "") + " " + String(ev.catActe || ""))) return "suivi";
      return prof.defaultMode || "preop";
    }

    function isOncologicContext(ev, prof, sEntry) {
      const p = prof || {};
      const s = sEntry || {};
      const full = `${(ev && ev.title) || ""} ${(ev && ev.remarques) || ""} ${p.motif || ""} ${p.terrain || ""} ${p.terrainSuivi || ""} ${p.indicationInitiale || ""} ${p.gesteRetenu || ""} ${p.gesteRealise || ""} ${p.detailsProcedure || ""} ${s.materiel || ""} ${s.remarques || ""}`.toLowerCase();
      // Lésions bénignes explicites (OO, chondroblastome, ostéoblastome, Morton, bursite, KOA, gestes fonctionnels/nerveux) -> PAS d'imagerie de contrôle
      if (/ostéome\s+ostéo[ïi]de|\boo\b|chondroblastome|ostéoblastome|morton|bursite|interm[ée]tatarsien|\bkoa\b|kyste\s+osseux|n[ée]vrome\s+d['’]amputation|g[ée]nicul|facettaire|rhizolyse|clun[ée]al|f[ée]moro[\s\-]*cutan[ée]|\bfcl\b|arnold|trochant/i.test(full)) {
        return false;
      }
      // Contexte oncologique (métastase, lésion secondaire, épidurite, ECT, Ostéocool, néoplasie, carcinome, ADK, sarcome, myélome, lymphome, desmoïde, TCG) -> imagerie de contrôle
      if (/m[ée]tasta|l[ée]sion\s+secondaire|[ée]pidurite|\bect\b|[ée]lectrochimio|bl[ée]omycine|ost[ée]ocool|osteocool|\bocp\b|oncolog|n[ée]oplas|carcinom|ad[ée]nocarcinom|\badk\b|cbpnc|cbpc|sarcom|my[ée]lom|lymphom|desmo[ïi]de|\btcg\b|cellules\s+g[ée]antes|post[\s\-]*radioth[ée]rapie/i.test(full)) {
        return true;
      }
      return false;
    }

    function detectCroGestureType(ev, prof, sEntry) {
      const gestePrimary = `${ev.title || ""} ${prof.gesteRetenu || ""} ${prof.gesteRealise || ""} ${(sEntry && sEntry.materiel) || ""}`.toLowerCase();
      const ctx = `${gestePrimary} ${ev.remarques || ""} ${prof.motif || ""} ${prof.detailsProcedure || ""}`.toLowerCase();
      if (/(?:test\\s+anesth|infiltration[\\s\\-]*test|bloc\\s+test)/i.test(gestePrimary) && !/radiofréquence|\\brf\\b|neurolyse|venom/i.test(`${ev.title || ""} ${(sEntry && sEntry.materiel) || ""}`)) {
        if (/génicul|genicul/i.test(ctx)) return "test_anesth_genicule";
        if (/trochant/i.test(ctx)) return "test_trochanter";
        if (/facettaire|transverso[\\s\\-]*sacr|[ll]\\d[\\s\\-]*[llss]\\d/i.test(ctx)) return "test_facettaire";
        if (/échograph|\\becho\\b|névrome|amputation|gastrocn|\\bfcl\\b|cutané|fémoro|clunéal|intercostal|nerf/i.test(ctx)) return "test_nerf_echo";
        return "test_facettaire";
      }
      if (/infiltration/i.test(gestePrimary) && (/avant[\\s\\-]*pied|bursite|interm[ée]tatarsien|\\bpied\\b|(?:2|3)[eè]?m?e?\\s+espace/i.test(ctx)) && !/^cryo/i.test(String(ev.title || "").trim())) {
        return "infiltration_echo_pied";
      }
      if (/(?:radiofréquence|\\brf\\b|thermo[\\s\\-]*ablation)/i.test(gestePrimary) && /cimentoplastie/i.test(gestePrimary) && !/\\b([ctls]\\d{1,2})\\b|rachis|vert[ée]br/i.test(ctx)) {
        return "rf_cimento_os";
      }
      if (/ostéome\\s+ostéo[ïi]de|\\boo\\b|chondroblastome|ostéoblastome/i.test(gestePrimary)) return "rf_oo";
      if (/alcoolisation|scl[ée]roth[ée]rapie|\\bkoa\\b|kyste\\s+osseux\\s+an[ée]vr[yi]smal/i.test(gestePrimary)) return "koa_alcoolisation";
      if (/morton/i.test(gestePrimary) || (/morton/i.test(ctx) && !/sans\\s+névrome\\s+de\\s+morton/i.test(ctx))) return "cryo_morton";
      if (/desmo[ïi]de/i.test(gestePrimary) || /desmo[ïi]de/i.test(ctx)) return "cryo_desmoide";
      if (/\\bect\\b|électrochimio|electrochimio|bléomycine|bleomycine/i.test(ctx)) return "ect";
      if (/ostéocool|osteocool|\\bocp\\b|geste\\s+interventionnel\\s+rachidien/i.test(ctx)) return "osteocool";
      if (/ostéome\\s+ostéo[ïi]de|\\boo\\b|chondroblastome|ostéoblastome/i.test(ctx)) return "rf_oo";
      if (/\\bkoa\\b|kyste\\s+osseux\\s+an[ée]vr[yi]smal|alcoolisation|scl[ée]roth[ée]rapie/i.test(ctx)) return "koa_alcoolisation";
      if (/génicul|genicul/i.test(ctx)) {
        if (/test\\s+anesth|bloc\\s+test/i.test(ctx) && !/radiofréquence|\\brf\\b|neurolyse|venom/i.test(`${ev.title || ""} ${(sEntry && sEntry.materiel) || ""}`)) {
          return "test_anesth_genicule";
        }
        return "rf_genicules";
      }
      if (/rhizolyse|(?:radiofréquence|\\brf\\b|neurolyse).*facettaire|facettaire.*(?:radiofréquence|\\brf\\b|neurolyse)/i.test(ctx)) return "rf_facettaire";
      if (/(?:radiofréquence|\\brf\\b|neurolyse|cryoneurolyse).*(?:nerf|névrome|amputation|fémoro|femoro|cutané|\\bfcl\\b|clunéal|cluneal|intercostal|pulsée|pulsee)|rfna/i.test(ctx)) return "rf_nerf_pulse";
      if (/test\\s+anesth|bloc\\s+test/i.test(ctx)) {
        if (/trochant/i.test(ctx)) return "test_trochanter";
        if (/échograph|\\becho\\b|névrome|nerf/i.test(ctx)) return "test_nerf_echo";
        return "test_facettaire";
      }
      if (/arnold|grand\\s+occipital/i.test(ctx)) return "infiltration_arnold";
      if (/épidurale|epidurale|interlamaire/i.test(ctx)) return "infiltration_epidurale";
      if (/inter[\\s\\-]*articulaire\\s+post|articulaires?\\s+post|infiltration\\s+articulaire\\s+post/i.test(ctx)) return "infiltration_iap";
      if (/vissage/i.test(ctx)) return "vissage_cimento";
      if (/vertébroplastie|vertebroplastie|cimentoplastie|sacroplastie/i.test(ctx)) {
        if (/fracture|tassement|ostéopor/i.test(ctx)) return "vertebro_fracture";
        return "vertebro_secondaire";
      }
      if (/cryo/i.test(gestePrimary) || (/cryo/i.test(ctx) && !/éventuelle\\s+cryothérapie|avant.*cryothérapie/i.test(ctx))) return "cryo_desmoide";
      if (/radiofréquence|\\brf\\b|thermo[\\s\\-]*ablation/i.test(gestePrimary)) return "rf_oo";
      if (ev.category === "biopsie" || /^biopsie/i.test(String(ev.title || "").trim()) || /biopsie/i.test(ctx)) return "biopsie";
      return "generic";
    }

    function buildPatientCroText(ev) {
      const prof = inferPatientCrProfile(ev);
      const sEntry = getSuiviEntry(ev);
      if (prof && prof.customCroBody) {
        return prof.customCroBody;
      }
      const gType = detectCroGestureType(ev, prof, sEntry);
      const isOnco = isOncologicContext(ev, prof, sEntry);
      const isFem = Boolean(prof.fem);
      const patNom = isFem ? "Patiente" : "Patient";
      const lePat = isFem ? "La patiente" : "Le patient";
      const vuAccord = isFem ? "vue" : "vu";
      const recuAccord = isFem ? "reçue" : "reçu";
      const revuAccord = isFem ? "revue" : "revu";
      const recontacteAccord = isFem ? "recontactée" : "recontacté";
      const adresseAccord = isFem ? "Adressée" : "Adressé";
      const civNom = (prof.civiliteNom && !prof.civiliteNom.includes("À préciser"))
        ? prof.civiliteNom
        : (ev.patient || "[<Nom Prénom>]");
      const ageVal = (prof.age && !prof.age.includes("À préciser") && !prof.age.includes("[<")) ? prof.age : null;
      const matNote = (sEntry && sEntry.materiel && sEntry.materiel.trim()) ? sEntry.materiel.trim() : "";
      const isKnownField = (v) => Boolean(v && !/à préciser|\\[<.*>\\]/i.test(String(v)));
      const knownMotif = isKnownField(prof.motif) ? String(prof.motif).trim() : "";
      const knownIndic = isKnownField(prof.indicationInitiale) ? String(prof.indicationInitiale).trim() : knownMotif;
      const knownTerrain = isKnownField(prof.terrain) ? String(prof.terrain).trim() : "";

      const fullCtx = `${ev.title || ""} ${ev.remarques || ""} ${prof.motif || ""} ${prof.gesteRetenu || ""} ${prof.detailsProcedure || ""} ${prof.terrain || ""}`;
      const levelMatch = fullCtx.match(/\\b([CTLS]\\d{1,2}(?:\\s*[–-]\\s*[CTLS]\\d{1,2})?)\\b/i);
      const levelStr = levelMatch ? levelMatch[1].toUpperCase() : null;
      const sideMatch = fullCtx.match(/\\b(droit|droite|gauche|bilatéral|bilatérale)\\b/i);
      const sideStr = sideMatch ? sideMatch[1].toLowerCase() : null;
      const docMatch = fullCtx.match(/adressé[e]?\\s+par\\s+(?:le\\s+)?((?:Pr|Dr|Docteur|Professeur)\\.?\\s+(?:[A-ZÉÈÊËÀÂÎÏÔÙÛÇ][a-zéèêëàâîïôùûç\\-]*\\.?\\s*)+(?:(?:&|et)\\s*(?:Pr|Dr|Docteur|Professeur)\\.?\\s+(?:[A-ZÉÈÊËÀÂÎÏÔÙÛÇ][a-zéèêëàâîïôùûç\\-]*\\.?\\s*)+)?)/i);
      const refDoc = docMatch ? docMatch[1].trim() : null;

      // 1. Ablation de tumeur desmoïde / Cryothérapie sous contrôle scanner (Trame Word sans inventer la topographie)
      if (gType === "cryo_desmoide") {
        const isDesmoide = /desmo[ïi]de/i.test(fullCtx);
        const hasBiopsie = /biopsie/i.test(fullCtx);
        let desmoLoc = "[<localisation à préciser>]";
        if (/paroi\\s+thoracique\\s+ant[ée]rieure\\s+gauche/i.test(fullCtx)) desmoLoc = "de la paroi thoracique antérieure gauche";
        else if (/paroi\\s+thoracique\\s+ant[ée]rieure\\s+droite/i.test(fullCtx)) desmoLoc = "de la paroi thoracique antérieure droite";
        else if (/paroi\\s+thoracique/i.test(fullCtx)) desmoLoc = `de la paroi thoracique${sideStr ? ` ${sideStr}` : ""}`;
        else if (/flanc\\s+gauche/i.test(fullCtx)) desmoLoc = "du flanc gauche";
        else if (/sus[\\s\\-]*claviculaire/i.test(fullCtx)) desmoLoc = "du creux sus-claviculaire";
        else if (/paravertebral|paravertébral/i.test(fullCtx)) desmoLoc = `du nodule paravertébral ${sideStr || "[<côté>]"}`;
        else if (/hanche/i.test(fullCtx)) desmoLoc = `de la hanche ${sideStr ? sideStr : "[<droite / gauche>]"}`;
        else if (/tcg|cellules\\s+géantes/i.test(fullCtx)) desmoLoc = `du genou ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/chondroblastome/i.test(fullCtx)) desmoLoc = `du tibia / genou ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/masse\\s+pleurale|t7/i.test(fullCtx)) desmoLoc = "thoracique pariétale droite (T7)";
        else if (/trapèze|trapeze/i.test(fullCtx)) desmoLoc = "du trapèze";
        else if (levelStr) desmoLoc = `rachidienne (${levelStr})`;

        const titleLine1 = isDesmoide
          ? "Ablation de tumeur desmoïde"
          : (hasBiopsie ? "Biopsie et cryothérapie sous contrôle scanner" : "Cryothérapie sous contrôle scanner");
        const titleLine2 = isDesmoide ? "Cryothérapie sous contrôle scanner" : "";
        const indicLine = knownMotif
          ? `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif}${knownTerrain ? ` (${knownTerrain})` : ""}.`
          : (isDesmoide
              ? `${patNom} de ${ageVal || "[<âge>]"} ans présentant une tumeur desmoïde ${desmoLoc}.`
              : `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${desmoLoc !== "[<localisation à préciser>]" ? `une lésion ${desmoLoc} [<nature à préciser>]` : "[<lésion / localisation à préciser>]"}${refDoc ? ` (${adresseAccord.toLowerCase()} par ${refDoc})` : ""}.`);
        const conclLine = isDesmoide
          ? `Cryothérapie de la tumeur desmoïde ${desmoLoc}, techniquement satisfaisante.`
          : `${hasBiopsie ? "Biopsie et cryothérapie" : "Cryothérapie"} ${desmoLoc !== "[<localisation à préciser>]" ? desmoLoc : "de [<localisation>]"}, techniquement satisfaisante.`;
        const cryoFollowUpLine = (isOnco || isDesmoide)
          ? `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois avec une IRM de contrôle.`
          : `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois.`;

        return [
          titleLine1,
          ...(titleLine2 ? [titleLine2] : []),
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication:",
          indicLine,
          `Décision collégiale de traitement par ${hasBiopsie ? "biopsie et cryothérapie" : "cryothérapie"}`,
          "",
          "",
          "Technique - Résultats:",
          `${patNom} précédemment ${vuAccord} en consultation et consultation d'anesthésie.`,
          "Informations du patient.",
          "Sous anesthésie générale.",
          "Installation en [<décubitus / procubitus>].",
          "Repérage lésionnel par scanner.",
          "",
          "",
          ...(hasBiopsie ? ["[<Réalisation préalable de prélèvements biopsiques adressés en anatomopathologie.>]", ""] : []),
          `Abord de la lésion sous contrôle scannographique et mise en place de ${matNote || "[<deux aiguilles IceRod>]"}`,
          "",
          "",
          ...(isDesmoide ? ["Protection des tissus mous à l'aide d'injection sous contrôle échographique / scannographique de [<sérum physiologique / hydrodissection / carbodissection>]."] : []),
          "Réalisation d'un premier cycle de cryothérapie pendant 10 minutes.",
          "Rechauffement passif pendant 9 minutes et actif pendant 1 minute. ",
          "Réalisation d'un deuxième cycle de cryothérapie pendant 6 minutes.",
          "",
          "",
          "Ablation du matériel.",
          "Stéristrip, pansement sec. ",
          "Pas de complication au cours ou au décours du geste.",
          "",
          "",
          "Conclusion:",
          conclLine,
          "",
          "",
          cryoFollowUpLine,
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 2. Ablation de névrome de Morton / Cryothérapie sous contrôle scanner (aligné sur CR op morton)
      if (gType === "cryo_morton") {
        const espMatch = fullCtx.match(/\\b([23])\\s*(?:e|ème)\\s*espace/i);
        const espStr = espMatch ? `${espMatch[1]}ème espace interdigital` : "3ème espace interdigital";
        const mortonSide = sideStr === "droite" ? "droit" : (sideStr || "[<droit / gauche>]");
        const mmMatch = fullCtx.match(/(\\d+(?:[.,]\\d+)?\\s*mm)/i);
        const mmClause = mmMatch ? ` (${mmMatch[1].replace(/\\s+/g, " ")})` : "";
        let needleDesc = "une aiguille IceSeed Cx 175mm";
        if (/iceseed|icerod|icesphere|aiguille/i.test(matNote)) {
          const cleanNeedle = matNote.replace(/\\b\\d+\\s*(?:s|sec|secondes?|min|minutes?)\\b.*$/i, "").trim();
          if (cleanNeedle) {
            needleDesc = /^une\\s+/i.test(cleanNeedle) ? cleanNeedle : `une aiguille ${cleanNeedle}`;
          }
        }
        let secondCycleDesc = "3 minutes 30 à 30%";
        const cycMatch = (matNote + " " + fullCtx).match(/(\\d+)\\s*(?:min|minutes?)\\s*(\\d{2})?\\s*(?:à\\s*)?(\\d{1,3}\\s*%)/i);
        if (cycMatch) {
          const mins = cycMatch[1];
          const secs = cycMatch[2] ? ` ${cycMatch[2]}` : "";
          const pct = cycMatch[3].replace(/\\s+/g, "");
          secondCycleDesc = `${mins} minutes${secs} à ${pct}`;
        }
        const echecLine = /diprost[èe]ne/i.test(fullCtx)
          ? "Echec de traitement médical (semelles orthopédiques) et infiltratif (Diprostène)."
          : "Echec de traitement médical et infiltratif. ";
        return [
          "Ablation de névrome de Morton",
          "Cryothérapie sous contrôle scanner",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication:",
          `${patNom} de ${ageVal || "[<âge>]"} ans présentant un névrome de Morton du ${espStr} du pied ${mortonSide}${mmClause}.`,
          echecLine,
          "",
          "",
          "Technique - Résultats:",
          `${patNom} précédemment ${vuAccord} en consultation.`,
          "Informations du patient.",
          "Sous anesthésie locale.",
          "Installation en décubitus.",
          "Repérage lésionnel par échographie et scanner.",
          "",
          "",
          `Abord de la lésion sous contrôle échographique et mise en place d'${needleDesc}`,
          "",
          "",
          "Réalisation d'un premier cycle de cryothérapie pendant 30 secondes à 5%",
          `Réalisation d'un cycle de ${secondCycleDesc}`,
          "",
          "",
          "Ablation du matériel.",
          "Stéristrip, pansement sec. ",
          "Pas de complication au cours ou au décours du geste.",
          "",
          "",
          "Conclusion:",
          "Cryothérapie techniquement satisfaisante.",
          "Repos de toute activité sportive en charge pendant 6 semaines.",
          `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois.`,
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 3. Electrochimiothérapie sous contrôle scanner (Trame Word sans inventer la lésion ni le médecin adresseur)
      if (gType === "ect") {
        const ectSite = /pied/i.test(fullCtx) ? "du pied" : "de [<localisation à préciser>]";
        return [
          "Electrochimiothérapie sous contrôle scanner",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication:",
          `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif || "[<nature et localisation de la lésion à préciser>]"}.`,
          "Décision collégiale de traitement par électrochimiothérapie [<à visée antalgique>] [<à visée de contrôle carcinologique local>].",
          `${adresseAccord} par ${refDoc || "le Docteur [<médecin adresseur>]"}`,
          "",
          "",
          "Technique - Résultats:",
          `${patNom} précédemment ${vuAccord} en consultation et consultation d'anesthésie.`,
          "Informations du patient.",
          "Sous anesthésie générale.",
          "Installation en [<décubitus / procubitus>].",
          "Repérage lésionnel par scanner.",
          "",
          "",
          `Abord de la lésion sous contrôle scannographique et mise en place de ${matNote || "[<nombre>] aiguilles [<17G 16cm 40mm>]"} `,
          "",
          "",
          "Injection de 15mg/m2 de Bléomycine IV. ",
          "",
          "",
          "[<Réalisation d'un premier cycle de traitement.",
          "Pull back de [<...>] cm de l'ensemble des électrodes et réalisation d'un deuxième cycle de traitement.>]",
          "",
          "",
          "Ablation du matériel.",
          "Pansement sec. ",
          "Pas de complication au cours ou au décours du geste.",
          "",
          "",
          "Conclusion:",
          `Electrochimiothérapie ${ectSite} techniquement satisfaisante.`,
          "",
          "",
          `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois avec une IRM de contrôle. `,
          "",
          "",
          "Pr A. FEYDY ",
          "Pr A. DOHAN",
          "Dr MP TALABARD ",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 4. INJECTION THERAPEUTIQUE de STEROÏDE / EPIDURALE PAR VOIE INTERLAMAIRE / SOUS SCANNER
      if (gType === "infiltration_epidurale") {
        return [
          "INJECTION THERAPEUTIQUE de STEROÏDE",
          "EPIDURALE PAR VOIE INTERLAMAIRE ",
          "SOUS SCANNER ",
          "",
          `${patNom} : ${civNom}`,
          "",
          "INDICATION",
          "Lomboradiculalgie [<>]",
          `${patNom} ${recuAccord} en consultation de radiologie interventionnelle préalable`,
          "",
          "",
          "Pas d’antécédent de chirurgie rachidienne, pas de traitement anticoagulant ou de trouble de l’hémostase primaire, et pas d’allergie grave à un produit de contraste iodé",
          "",
          "TECHNIQUE ET RESULTAT",
          "Clichés standards :",
          "Aspect normal de la trame osseuse",
          "",
          "Procédure interventionnelle :",
          "Décubitus ventral avec cale ventrale",
          "Asepsie cutanée : Première désinfection cutanée à la Bétadine® alcoolique. Deuxième passage après séchage. Mise en place d’un champ chirurgical fenêtré",
          "",
          "",
          " - Repérage scannographique",
          "",
          `- Ponction par voie interlamaire ${levelStr ? levelStr : "[<étage>]"} de l'espace épidural, sous pression continue `,
          "- Injection de 2cc de produit de contraste hydrosoluble non neuro-toxique qui passe au sein de l'espace épidural, sans opacification vasculaire, puis injection de 2cc d'Hydrocortancyl",
          "",
          "",
          "CONCLUSION",
          "Procédure sans particularité",
          "Absence de complication per et post-procédure",
          "Conseils d’usage : repos relatif, et absence d’activité sportive.",
          `${patNom} prévenu${isFem ? "e" : ""}  de la possible recrudescence des douleurs pendant 24-48h`,
          "Nous sommes à votre disposition pour réitérer la procédure en cas d’amélioration incomplète des symptômes",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 5. INJECTION THERAPEUTIQUE de STEROÏDE / INTER ARTICULAIRE POSTERIEURE / SOUS SCANNER
      if (gType === "infiltration_iap") {
        return [
          "INJECTION THERAPEUTIQUE de STEROÏDE",
          "INTER ARTICULAIRE POSTERIEURE",
          "SOUS SCANNER ",
          "",
          `${patNom} : ${civNom}`,
          "",
          "INDICATION",
          "Lombalgie sur arthropathie facettaire postérieure ",
          "",
          "",
          "Pas d’antécédent de chirurgie rachidienne, pas de traitement anticoagulant ou de trouble de l’hémostase primaire, et pas d’allergie grave à un produit de contraste iodé",
          "",
          "TECHNIQUE ET RESULTAT",
          "Clichés standards :",
          "Aspect normal de la trame osseuse",
          "",
          "Procédure interventionnelle :",
          "Décubitus ventral avec cale ventrale",
          "Asepsie cutanée : Première désinfection cutanée au Bactiseptic. Deuxième passage après séchage. Mise en place d’un champ chirurgical fenêtré",
          "",
          "",
          " - Repérage scannographique ",
          `- Ponction par voie postérieure des articulaires ${levelStr ? levelStr : "[<étage>]"}`,
          "- Injection de 2cc de produit de contraste hydrosoluble non neuro-toxique qui passe dans le recessus articulaire, sans opacification vasculaire, puis injection de 2cc d'Hydrocortancyl",
          "",
          "",
          "CONCLUSION",
          "Procédure sans particularité",
          "Absence de complication per et post-procédure",
          "Conseils d’usage : repos relatif, et absence d’activité sportive.",
          `${patNom} prévenu${isFem ? "e" : ""}  de la possible recrudescence des douleurs pendant 24-48h`,
          "Nous sommes à votre disposition pour réitérer la procédure en cas d’amélioration incomplète des symptômes",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 6. INJECTION THERAPEUTIQUE de STEROÏDE / NERF GRAND OCCIPITAL / SOUS SCANNER
      if (gType === "infiltration_arnold") {
        return [
          "INJECTION THERAPEUTIQUE de STEROÏDE",
          "NERF GRAND OCCIPITAL",
          "SOUS SCANNER ",
          "",
          `${patNom} : ${civNom}`,
          "",
          "INDICATION",
          "Névralgie d'Arnold [<droite>] [<gauche>]",
          "",
          "TECHNIQUE ET RESULTAT",
          "",
          "Procédure interventionnelle :",
          "Décubitus ventral avec cale ventrale",
          "Asepsie cutanée : Première désinfection cutanée au Bactiseptic. Deuxième passage après séchage. Mise en place d’un champ chirurgical fenêtré",
          "",
          "",
          " - Repérage scannographique ",
          "- Ponction par voie postérieure à hauteur de l'épineuse de C1, entre le muscle oblique caudal inférieur de la tête et le muscle semi-épineux.",
          "- Injection de 2cc de produit de contraste hydrosoluble non neuro-toxique qui passe dans l'espace inter-musculaire, sans opacification vasculaire, puis injection de 2cc d'Hydrocortancyl",
          "",
          "",
          "CONCLUSION",
          "Procédure sans particularité",
          "Absence de complication per et post-procédure",
          "Conseils d’usage : repos relatif, et absence d’activité sportive.",
          "",
          "",
          `${patNom} prévenu${isFem ? "e" : ""}  de la possible recrudescence des douleurs pendant 24-48h`,
          "Nous sommes à votre disposition pour réitérer la procédure en cas d’amélioration incomplète des symptômes",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 7. Ostéocool sous contrôle scanner (Trame Word sans inventer le primitif ni de fuite discale)
      if (gType === "osteocool") {
        const osteoIndic = knownMotif
          ? `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif}${knownTerrain ? ` (${knownTerrain})` : ""}.`
          : `${patNom} de ${ageVal || "[<âge>]"} ans présentant une lésion vertébrale de ${levelStr || "[<niveau>]"} [<contexte clinique / histologique à préciser>].`;
        return [
          "Ostéocool sous contrôle scanner",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication:",
          osteoIndic,
          "Décision collégiale de traitement par radiofréquence [<à visée antalgique / de contrôle carcinologique local>] et cimentoplastie.",
          "",
          "",
          "Technique - Résultats:",
          `${patNom} précédemment ${vuAccord} en consultation et consultation d'anesthésie.`,
          "Informations du patient.",
          "Sous anesthésie générale.",
          "Installation en procubitus.",
          "Repérage lésionnel par scanner.",
          "",
          "",
          `Abord de la lésion sous contrôle scannographique et mise en place de ${matNote || "[<2 trocards 10G>] et [<deux sondes OCP 20mm>]"}`,
          "",
          "",
          "Réalisation d'un premier cycle de traitement de [<15min>] à [<70°>]",
          "Préparation du ciment Vertaplex et injection de [<...>] cc de ciment dans le corps vertébral, avec un bon remplissage de plateau à plateau.",
          "[<Pas de fuite discale ni épidurale.>]",
          "",
          "",
          "Ablation du matériel.",
          "Pansement sec. ",
          "Pas de complication au cours ni au décours du geste.",
          "",
          "",
          "Conclusion:",
          `Radiofréquence par Ostéocool et cimentoplastie de ${levelStr || "[<niveau>]"} sans complication. `,
          "",
          "",
          `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois avec une IRM de contrôle. `,
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 8. Radiofréquence d'ablation nerveuse / Nerfs géniculés
      if (gType === "rf_genicules" || gType === "test_anesth_genicule") {
        return [
          "Radiofréquence d'ablation nerveuse",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          "Gonalgies persistantes: indication à une neurolyse des nerfs géniculés",
          "Deux tests anesthésiques réalisés le [<>] et le [<>]",
          "EVA basale: [<>]",
          "",
          "1er bloc test: [<>]",
          "2nd bloc test:[<>]",
          "",
          "",
          "Technique",
          "Installation en décubitus",
          "Repérage sous échographie.",
          "En conditions d'asepsie stricte. ",
          "Anesthésie cutanée et sous cutanée avec l'injection de 10cc de Xylocaïne. ",
          "Mise en place de 3 canules Venom 20G au contact des nerfs géniculés supéro-médial, supéro-latéral et inféro-médial",
          "Test sensitif et moteur: pas de douleur ni de réaction motrice. ",
          "",
          "",
          "Injection de 5cc de Xylocaïne 1% et 5cc de Naropeïne 2.5%. ",
          "Réalisation de 2 cycles de RF continue à 60° - 60s",
          "Injection de 2cc de d'Hydrocortancyl sur chaque zone d'ablation. ",
          "",
          "",
          "Retrait du matériel. Pansement sec.",
          "Pas de complication au décours.",
          "",
          "",
          "Conclusion",
          "Neurolyse des nerfs géniculés techniquement satisfaisante",
          "Sans complication [<>]",
          "Téléconsultation à un peu plus d'un mois. ",
          "",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 9. Ablation Ostéome Ostéoïde / Chondroblastome — Radiofréquence sous contrôle scanner (lésions bénignes : téléconsultation à un peu plus d'un mois, sans imagerie de contrôle)
      if (gType === "rf_oo") {
        const isChondro = /chondroblastome/i.test(fullCtx);
        let lesionTitle = isChondro ? "Ablation de Chondroblastome" : "Ablation Ostéome Ostéoïde";
        let lesionDesc = isChondro ? "un chondroblastome" : "un ostéome ostéoïde";
        let siteDesc = "[<localisation à préciser>]";
        if (/col\\s+f[ée]moral/i.test(fullCtx)) siteDesc = `du col fémoral ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/f[ée]mur|f[ée]moral/i.test(fullCtx)) siteDesc = `du fémur ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/genou/i.test(fullCtx)) siteDesc = `du genou ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/coude/i.test(fullCtx)) siteDesc = `du coude ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/tibia\\s+proximal\\s+gauche/i.test(fullCtx)) siteDesc = "du tibia proximal gauche";
        else if (/tibia/i.test(fullCtx)) siteDesc = `du tibia ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (/astragale|talus/i.test(fullCtx)) siteDesc = `de l'astragale ${sideStr ? sideStr : "[<droit / gauche>]"}`;
        else if (levelStr) siteDesc = `de ${levelStr}`;

        const extraDetail = /distance.*lame\\s+sous[\\s\\-]*chondrale/i.test(fullCtx)
          ? " (à distance de la lame sous-chondrale)"
          : "";

        return [
          lesionTitle,
          "Radiofréquence sous contrôle scanner",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication:",
          `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${lesionDesc} ${siteDesc}${extraDetail}. `,
          "Décision de traitement par radiofréquence.",
          "",
          "",
          "Technique - Résultats:",
          `${patNom} précédemment ${vuAccord} en consultation et consultation d'anesthésie.`,
          "Informations du patient.",
          "Sous anesthésie générale.",
          "Installation en [<décubitus / procubitus>].",
          "Repérage lésionnel par scanner.",
          "",
          "",
          "Abord de la lésion à l'aide d'une coaxiale [<Arrow 11G 6cm>] par voie [<voie d'abord>].",
          "",
          "",
          "[<Réalisation d'une biopsie à l'aide d'une tréphine 13G.>]",
          `Positionnement de l'aiguille de radiofréquence ${matNote || "[<Covidien 7mm / 10mm - 150mm>]"} au sein de la lésion.`,
          "Réalisation d'un cycle de radiofréquence ablative à 90° pendant 6 minutes.",
          "",
          "",
          "Ablation du matériel.",
          "Pansement sec. ",
          "Pas de complication au cours ou au décours du geste.",
          "",
          "",
          "Conclusion:",
          `Radiofréquence ${isChondro ? "du chondroblastome" : "de l'ostéome ostéoïde"} ${siteDesc}, techniquement satisfaisante.`,
          "",
          "",
          `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois. `,
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 10. Radiofréquence d'ablation nerveuse / RF pulsée ou Cryoneurolyse nerf périphérique
      if (gType === "rf_nerf_pulse") {
        let nerfDesc = "nerf [<fémoro-cutané superficiel / nerf à préciser>]";
        if (/intercostal/i.test(fullCtx)) nerfDesc = `nerf intercostal ${sideStr || "[<droit / gauche>]"}`;
        else if (/clunéal|cluneal/i.test(fullCtx)) nerfDesc = `nerf clunéal ${sideStr || "[<droit / gauche>]"}`;
        else if (/cutané\\s+latéral|fémoro[\\s\\-]*cutané|\\bfcl\\b/i.test(fullCtx)) nerfDesc = `nerf cutané latéral de la cuisse ${sideStr || "[<droit / gauche>]"}`;
        else if (/névrome\\s+d['’]amputation|amputation|gastrocn/i.test(fullCtx)) nerfDesc = `névrome d'amputation (muscles gastrocnémiens, jambe ${sideStr || "droite"})`;
        const indicNerf = knownMotif
          ? `${capFirstLetter(knownMotif)}.`
          : `Douleur neuropathique sur une lésion du ${nerfDesc}.`;
        return [
          "Radiofréquence d'ablation nerveuse",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          indicNerf,
          "Deux tests anesthésiques réalisés le [<>] et le [<>]",
          "EVA basale: [<>]",
          "1er bloc test: [<>]",
          "2nd bloc test:[<>]",
          "",
          "",
          "Technique",
          "Installation en décubitus",
          "Repérage sous échographie / scanner.",
          "En conditions d'asepsie stricte. ",
          "Anesthésie cutanée et sous cutanée avec l'injection de 2cc de Xylocaïne. ",
          "Mise en place d'une canule Venom 20G au contact du nerf. ",
          "Test sensitif et moteur: pas de douleur ni de réaction motrice. ",
          "",
          "",
          "Injection de 5cc de Xylocaïne. ",
          "Réalisation de 2 cycles de RF pulsée à 42° - 120s par cycle. ",
          "Injection de 3cc de d'Hydrocortancyl et 5cc de Naropeine 2.5% au contact de la zone d'ablation. ",
          "",
          "",
          "Retrait du matériel. Pansement sec.",
          "Pas de complication au décours.",
          "",
          "",
          "Conclusion",
          `RF pulsée du ${nerfDesc}. `,
          "",
          "",
          "Téléconsultation à un peu plus d'un mois. ",
          "",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 11. Radiofréquence d'ablation nerveuse / Syndrome facettaire / Rhizolyse
      if (gType === "rf_facettaire") {
        return [
          "Radiofréquence d'ablation nerveuse",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          "Syndrome facettaire de topographie [<>].",
          "Deux tests anesthésiques réalisés le [<>] et le [<>]",
          "EVA basale: [<>]",
          "1er bloc test: [<>]",
          "2nd bloc test:[<>]",
          "",
          "",
          "Technique",
          "Installation en décubitus",
          "Repérage sous échographie.",
          "En conditions d'asepsie stricte. ",
          "Anesthésie cutanée et sous cutanée avec l'injection de 10cc de Xylocaïne. ",
          "Mise en place d'une canule Venom 20G au contact du nerf. ",
          "Test sensitif et moteur: pas de douleur ni de réaction motrice. ",
          "",
          "",
          "Injection de 5cc de Xylocaïne 1% et 5cc de Naropeïne 2.5%. ",
          "Réalisation de 1 cycle de RF continue à 80° - 90s",
          "Injection de 2cc de d'Hydrocortancyl sur chaque zone d'ablation. ",
          "",
          "",
          "Retrait du matériel. Pansement sec.",
          "Pas de complication au décours.",
          "",
          "",
          "Conclusion",
          "Rhizolyse [<>]",
          "Sans complication ",
          "Téléconsultation à un peu plus d'un mois. ",
          "",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 12. Test anesthésique / Douleur péri-trochantérienne
      if (gType === "test_trochanter") {
        return [
          "Test anesthésique",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          "Douleur péri-trochantérienne [<droite >][<gauche>]",
          "Premier test anesthésique.",
          "EVA basale [<>]/10",
          "",
          "",
          "Technique",
          "Installation en procubitus",
          "En conditions d'asepsie stricte. ",
          "Mise en place d'une aiguille 20G au contact du grand trochanter, sur le trajet théorique des branches sensitives du nerf fémoral",
          "",
          "",
          "Injection de 2cc de Visipaque pour confirmer l'absence d'opacification vasculaire ",
          "Injection d'un mélange 2/3 1/3 Naropéine 7.5% et Xylocaine 1% (10cc)",
          "",
          "",
          "Retrait du matériel. Pansement sec.",
          "Pas de complication au décours.",
          "",
          "",
          "Conclusion",
          "Test anesthésique techniquement satisfaisant.",
          "",
          `${lePat} doit suivre l'évolution sa douleur pendant 4 à 6h après le test et sera ${recontacteAccord} dans 3 semaines `,
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD (CCA) "
        ].join("\\n");
      }

      // 13. Test anesthésique / Syndrome facettaire
      if (gType === "test_facettaire") {
        return [
          "Test anesthésique",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          "Syndrome facettaire de topographie [<L5-S1 droite>].",
          "Premier test anesthésique.",
          "EVA basale [<.../10>]",
          "",
          "",
          "Technique",
          "Installation en procubitus",
          "En conditions d'asepsie stricte. ",
          "Mise en place d'une aiguille 20G dans les gouttières transverso-sacrées [<droites >][< L5-S1>] et[< L4-L5>]",
          "Contrôle scannographique du bon positionnement des aiguilles.",
          "",
          "",
          "Injection d'un mélange 2/3 1/3 Naropéine 7.5% et Xylocaine 1%",
          "",
          "",
          "Retrait du matériel. Pansement sec.",
          "Pas de complication au décours.",
          "",
          "",
          "Conclusion",
          "Test anesthésique techniquement satisfaisant.",
          `${lePat} doit suivre l'évolution sa douleur pendant 4 à 6h après le test. `,
          "",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 14. VERTEBROPLASTIE PERCUTANEE / Lésion secondaire (Sans inventer "cancer pulmonaire EGFR muté" ni "Fuite épidurale")
      if (gType === "vertebro_secondaire") {
        return [
          "VERTEBROPLASTIE PERCUTANEE ",
          "",
          `${patNom} : ${civNom}`,
          "",
          "INDICATION",
          `Lésion secondaire de ${levelStr || "[<niveau>]"} dans un contexte de [<contexte carcinologique à préciser>].`,
          "Pas d’antécédent de chirurgie rachidienne",
          "Pas de traitement anticoagulant ou de trouble de l’hémostase primaire, et pas d’allergie grave à un produit de contraste iodé",
          "",
          "",
          "TECHNIQUE ET RESULTAT",
          "Sous anesthésie générale",
          "Décubitus ventral",
          "Asepsie cutanée : Première désinfection cutanée à la Chlorexidine. Deuxième passage après séchage. ",
          "Mise en place d’un champ chirurgical fenêtré",
          `_ Abord [<unipédiculaire / bipédiculaire>] du corps vertébral de ${levelStr || "[<niveau>]"} sous contrôle scanographique`,
          "_ Mise en place de trocards osseux Arrow 6cm ",
          "_ Préparation du ciment",
          "_ Remplissage du système Vertaplex",
          "_ Injection de [<2cc>] de ciment au sein du corps vertébral sous contrôles scanner répétés",
          "Pas de fuite discale ni épidurale. ",
          "",
          "Absence de complication per et post-procédure, notamment pas de déficit moteur ou sensitif. ",
          "Conseils d’usage : repos relatif, lever possible, antalgique si douleur",
          "Téléconsultation de suivi à un peu plus d'un mois après une IRM injectée de contrôle.",
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 15. VERTEBROPLASTIE PERCUTANEE / Fracture vertébrale
      if (gType === "vertebro_fracture") {
        return [
          "VERTEBROPLASTIE PERCUTANEE ",
          "",
          `${patNom} : ${civNom}`,
          "",
          "INDICATION",
          `Fracture vertébrale de ${levelStr || "[<niveau>]"} avec perte de hauteur du plateau [<supérieur / inférieur>] `,
          "Il s'y associe un signal de type oedémateux de la médullaire osseuse.",
          `${patNom} ${recuAccord} en consultation de radiologie interventionnelle préalable`,
          "Pas d’antécédent de chirurgie rachidienne",
          "Pas de traitement anticoagulant ou de trouble de l’hémostase primaire, et pas d’allergie grave à un produit de contraste iodé",
          "",
          "",
          "",
          "TECHNIQUE ET RESULTAT",
          "RADIOGRAPHIES :",
          "Confirmation des fractures vertébrales",
          "",
          "PROCÉDURE INTERVENTIONNELLE :",
          `Informations ${isFem ? "de la patiente" : "du patient"}`,
          "Décubitus ventral",
          "Asepsie cutanée : Première désinfection cutanée à la Bétadine®. Deuxième passage après séchage. ",
          "Mise en place d’un champ chirurgical fenêtré",
          "_ Anesthésie loco-régionale ",
          "_ Abord postéro-latéral [<gauche / droit>]",
          `_ Ponction par voie pédiculaire [<gauche / droite>] du corps vertébral de ${levelStr || "[<niveau>]"}`,
          "_ Contrôle scopique en temps réel",
          "_ Mise en place d'un système TAM KIT 3mm - 152mm",
          "_ Préparation du ciment",
          "_ Remplissage du système Vertaplex",
          "_ Injection de [<2cc>] de ciment au sein du foyer fracturaire",
          "Pas de fuite épidurale ou discale",
          "",
          "Absence de complication per et post-procédure",
          "Conseils d’usage : repos relatif, levé possible, antalgique si douleur",
          isOnco
            ? "Téléconsultation de suivi à un peu plus d'un mois avec imagerie de contrôle."
            : "Téléconsultation de suivi à un peu plus d'un mois.",
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD "
        ].join("\\n");
      }

      // 16. CIMENTOPLASTIE VISSAGE PERCUTANEE (Sans inventer "léiomyosarcome du caecum")
      if (gType === "vissage_cimento") {
        const vissageLoc = /aile\\s+iliaque/i.test(fullCtx)
          ? "de l'aile iliaque [<côté>] (post-radiothérapie)"
          : "[<localisation et contexte à préciser>]";
        return [
          "CIMENTOPLASTIE VISSAGE PERCUTANEE ",
          "",
          `${patNom} : ${civNom}`,
          "",
          "INDICATION",
          `Lésion / fragilité osseuse ${vissageLoc}.`,
          "Indication de vissage à visée de consolidation préventive",
          "",
          "",
          "TECHNIQUE ET RESULTAT",
          "Sous anesthésie générale",
          "Décubitus dorsal",
          "Asepsie cutanée : Première désinfection cutanée à la Chlorexidine. Deuxième passage après séchage. ",
          "Mise en place d’un champ chirurgical fenêtré",
          "_ Réalisation d'un CBCT de repérage",
          "_ Abord antérieur sous needle guidance",
          "_ Mise en place d'un trocard osseux TOCR 8G 150mm",
          "_ Mise en place d'une aiguille de Kirchner guide wire 300mm",
          `_ Retrait du trocard et mise en place d'une vis ${matNote || "[<Asnis 8mm ...mm>]"}`,
          "_ Contrôle CBCT",
          "[<_ Cathéthérisation de la vis par un trocard osseux TCD 11G 150mm ",
          "_ Préparation du ciment Vertaplex",
          "_ Injection de quelques cc à l'extrémité distale de la vis",
          "_ Contrôle CBCT>]",
          "",
          "_ Désinfection du point d'entrée et fermeture par [<2>] points de suture au Vycril 3 et colle biologique",
          "_ Pansement sec",
          "",
          "",
          "Absence de complication per et post-procédure",
          "",
          "",
          "SUITES OPÉRATOIRES:",
          "Repos relatif, lever possible, antalgique si douleur",
          "Ablation des points dans 10 jours ",
          isOnco
            ? "Téléconsultation à un peu plus d'un mois avec imagerie de contrôle"
            : "Téléconsultation à un peu plus d'un mois",
          "",
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD (CCA)"
        ].join("\\n");
      }

      // 17. ALCOOLISATION OSSEUSE SOUS CONTRÔLE SCANOGRAPHIQUE (aligné sur CR post op KOA + données consultation)
      if (gType === "koa_alcoolisation") {
        let koaLoc = "[<localisation à préciser>]";
        let koaTarget = "la lésion kystique";
        if (/cotyle\\s+gauche/i.test(fullCtx)) { koaLoc = "du toit du cotyle gauche"; koaTarget = "le toit du cotyle gauche"; }
        else if (/branche\\s+ilio[\\s\\-]*pubienne\\s+droite/i.test(fullCtx)) { koaLoc = "de la branche ilio-pubienne droite"; koaTarget = "la branche ilio-pubienne droite"; }
        else if (/branche\\s+ilio[\\s\\-]*pubienne\\s+gauche/i.test(fullCtx)) { koaLoc = "de la branche ilio-pubienne gauche"; koaTarget = "la branche ilio-pubienne gauche"; }
        else if (/ischion\\s+droit/i.test(fullCtx)) { koaLoc = "de l'ischion droit"; koaTarget = "l'ischion droit"; }
        else if (/iliaque\\s+droit/i.test(fullCtx)) { koaLoc = "iliaque droit"; koaTarget = "l'os iliaque droit"; }
        else if (/hum[ée]rus\\s+droit/i.test(fullCtx)) { koaLoc = "de l'humérus droit"; koaTarget = "l'humérus droit"; }
        else if (/bassin/i.test(fullCtx)) { koaLoc = `du bassin ${sideStr || "[<côté>]"}`; koaTarget = `le bassin ${sideStr || "[<côté>]"}`; }
        const withCimento = /cimentoplastie/i.test(fullCtx);
        const koaIndicLine = knownMotif
          ? `${capFirstLetter(knownMotif)} chez ${isFem ? "une patiente" : "un patient"} de ${ageVal || "[<âge>]"} ans symptomatique.`
          : `Kyste osseux anévrismal ${koaLoc} chez ${isFem ? "une patiente" : "un patient"} de ${ageVal || "[<âge>]"} ans symptomatique.`;
        const rcpLine = /rcp/i.test(knownTerrain)
          ? `Indication retenue conformément à la RCP (${knownTerrain.replace(/^.*?(RCP[^,.)]*).*$/i, "$1")}).`
          : `Indication à une alcoolisation osseuse percutanée${withCimento ? " +/- cimentoplastie" : ""} sous guidage scanographique.`;
        return [
          withCimento
            ? "ALCOOLISATION OSSEUSE +/- CIMENTOPLASTIE SOUS CONTRÔLE SCANOGRAPHIQUE"
            : "ALCOOLISATION OSSEUSE SOUS CONTRÔLE SCANOGRAPHIQUE",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          koaIndicLine,
          rcpLine,
          "",
          "Technique & Résultats",
          `${patNom} installé${isFem ? "e" : ""} en décubitus [<dorsal / ventral>] dans les conditions d'asepsie strictes.`,
          "Anesthésie générale.",
          "Mise en place d'un champ stérile et réalisation d'un scanner de repérage.",
          `On retrouve la lésion lytique intéressant ${koaTarget}.`,
          `À l'aide de ${matNote || "T'Am kit 13G 125mm"} :`,
          `- Mise en place d'un trocart osseux au sein de ${koaTarget}.`,
          "Opacification avec du produit de contraste dilué au sérum physiologique :",
          "- Opacification satisfaisante des logettes kystiques sans fuite extra-lésionnelle, intra-articulaire ni le long des structures nerveuses ou vasculaires de voisinage.",
          `- Injection intralésionnelle d'éthanol absolu [<volume cc, temps de pose et rinçage à préciser>]${withCimento ? ", complétée par [<injection de ... cc de ciment acrylique sous contrôles scanographiques répétés sans fuite extra-osseuse>]" : ""}.`,
          "Retrait du matériel.",
          "Pansement sec.",
          "Pas de complication au cours ou au décours du geste.",
          "",
          "Conclusion",
          `Alcoolisation osseuse${withCimento ? " et cimentoplastie" : ""} du kyste osseux anévrismal ${koaLoc} techniquement satisfaisante, sans complication immédiate.`,
          "",
          `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois.`,
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD"
        ].join("\\n");
      }

      // 18. THERMO-ABLATION PAR RADIOFRÉQUENCE ET CIMENTOPLASTIE OSSEUSE SOUS CONTRÔLE SCANOGRAPHIQUE (ex: récidive TCG condyle fémoral sur greffon)
      if (gType === "rf_cimento_os") {
        let osSite = "[<localisation osseuse à préciser>]";
        if (/condyle\\s+f[ée]moral/i.test(fullCtx)) osSite = `du condyle fémoral ${sideStr || ""}`.trim();
        else if (/f[ée]mur|f[ée]moral/i.test(fullCtx)) osSite = `fémorale ${sideStr || ""}`.trim();
        else if (/tibia/i.test(fullCtx)) osSite = `tibiale ${sideStr || ""}`.trim();
        else if (/cotyle|iliaque|bassin/i.test(fullCtx)) osSite = `du bassin ${sideStr || ""}`.trim();
        const rfCimIndic = knownMotif
          ? `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif}${knownTerrain ? ` (${knownTerrain})` : ""}.`
          : `${patNom} de ${ageVal || "[<âge>]"} ans présentant une lésion osseuse ${osSite}.`;
        return [
          "THERMO-ABLATION PAR RADIOFRÉQUENCE ET CIMENTOPLASTIE SOUS CONTRÔLE SCANOGRAPHIQUE",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication :",
          rfCimIndic,
          "Décision médico-chirurgicale de thermo-ablation percutanée par radiofréquence associée à une cimentoplastie de consolidation.",
          "",
          "Technique - Résultats :",
          `${patNom} précédemment ${vuAccord} en consultation et consultation d'anesthésie.`,
          "Informations du patient.",
          "Sous anesthésie générale.",
          "Installation en décubitus dans des conditions d'asepsie strictes.",
          "Repérage lésionnel par scanner.",
          "",
          `Abord osseux sous contrôle scannographique à l'aide d'un trocart coaxial ${matNote || "[<trocart 11G / 13G et sonde de radiofréquence>]" }.`,
          "Positionnement de la sonde de radiofréquence au sein de la cible lésionnelle et réalisation d'un cycle de thermo-ablation [<température / durée à préciser>].",
          "Préparation du ciment acrylique et injection contrôlée [<... cc>] de ciment de consolidation sous contrôles scanographiques répétés.",
          "Bon remplissage de la cavité traitée, sans fuite extra-lésionnelle ni intra-articulaire.",
          "",
          "Ablation du matériel.",
          "Pansement sec.",
          "Pas de complication au cours ni au décours du geste.",
          "",
          "Conclusion :",
          `Thermo-ablation par radiofréquence et cimentoplastie de consolidation ${osSite} techniquement satisfaisantes, sans complication immédiate.`,
          isOnco
            ? `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois avec imagerie de contrôle.`
            : `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois.`,
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD"
        ].join("\\n");
      }

      // 19. TEST ANESTHÉSIQUE SOUS GUIDAGE ÉCHOGRAPHIQUE (Névrome d'amputation / Nerf périphérique)
      if (gType === "test_nerf_echo") {
        let cibleEcho = "du nerf périphérique ciblé";
        if (/névrome\\s+d['’]amputation|amputation|gastrocn/i.test(fullCtx)) {
          cibleEcho = "du névrome d'amputation (muscles gastrocnémiens, jambe droite)";
        } else if (/cutané\\s+latéral|\\bfcl\\b|fémoro[\\s\\-]*cutané/i.test(fullCtx)) {
          cibleEcho = `du nerf cutané latéral de la cuisse ${sideStr || "[<droit / gauche>]"}`;
        } else if (/clunéal|cluneal/i.test(fullCtx)) {
          cibleEcho = `du nerf clunéal ${sideStr || "[<droit / gauche>]"}`;
        } else if (/intercostal/i.test(fullCtx)) {
          cibleEcho = `du nerf intercostal ${sideStr || "[<droit / gauche>]"}`;
        }
        const testEchoIndic = knownMotif
          ? `${capFirstLetter(knownMotif)}.`
          : `Douleurs neuropathiques persistantes dans le territoire ${cibleEcho}.`;
        return [
          "Test anesthésique sous guidage échographique",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication",
          testEchoIndic,
          "Bloc test anesthésique diagnostique afin de confirmer l'imputabilité dans la symptomatologie douloureuse avant d'envisager une éventuelle destruction percutanée par radiofréquence.",
          "EVA basale : [<>]/10",
          "",
          "Technique",
          "Installation adaptée en conditions d'asepsie stricte.",
          `Repérage échographique haute fréquence ${cibleEcho}.`,
          `Abord sous contrôle échographique temps réel à l'aide d'une aiguille ${matNote || "22G"} au contact immédiat de la cible nerveuse, en dehors de toute structure vasculaire.`,
          "Injection test d'un mélange d'anesthésiques locaux (Naropéine et Xylocaïne 1%, [<volume cc>]).",
          "Retrait du matériel. Pansement sec.",
          "Pas de complication au décours immédiat.",
          "",
          "Conclusion",
          `Bloc test anesthésique sous guidage échographique ${cibleEcho} techniquement satisfaisant.`,
          `EVA post-procédure immédiate : [<>]/10. ${lePat} doit relever l'évolution de sa douleur dans les 4 à 6 heures suivant le geste et sera ${recontacteAccord} en téléconsultation à un peu plus d'un mois.`,
          "",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 20. ÉCHOGRAPHIE ET INFILTRATION SOUS GUIDAGE ÉCHOGRAPHIQUE DE L'AVANT-PIED (Bursite intermétatarsienne / Avant-pied)
      if (gType === "infiltration_echo_pied") {
        const espInfilt = fullCtx.match(/\\b([1-4])\\s*(?:e|ème|er)\\s*espace/i);
        const espInfiltTxt = espInfilt ? `du ${espInfilt[1]}ème espace intermétatarsien` : "intermétatarsienne";
        const piedSide = sideStr === "droite" ? "droit" : (sideStr || "[<droit / gauche>]");
        const isBursite = /bursite/i.test(fullCtx);
        const infiltIndic = knownMotif
          ? `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif}${knownTerrain ? ` (${knownTerrain})` : ""}.`
          : `${patNom} de ${ageVal || "[<âge>]"} ans présentant des métatarsalgies de l'avant-pied ${piedSide}.`;
        return [
          "ÉCHOGRAPHIE ET INFILTRATION SOUS GUIDAGE ÉCHOGRAPHIQUE DE L'AVANT-PIED",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication :",
          infiltIndic,
          "",
          "Bilan échographique et Technique :",
          `${patNom} précédemment ${vuAccord} en consultation.`,
          `Réalisation dans le même temps du bilan échographique de l'avant-pied ${piedSide} retrouvant ${isBursite ? `une bursite ${espInfiltTxt} sans névrome de Morton individualisable` : `[<résultat échographique des espaces intermétatarsiens à préciser>]`}.`,
          "Désinfection cutanée rigoureuse en conditions d'asepsie stricte.",
          `Abord sous guidage échographique temps réel ${isBursite ? `de la bourse ${espInfiltTxt}` : `${espInfiltTxt} de l'avant-pied ${piedSide}`} à l'aide d'une aiguille fine ${matNote || "25G"}.`,
          "Injection in situ d'une dose de corticoïde retard ([<Diprostène / Hydrocortancyl>]) associée à de la Xylocaïne 1%.",
          "Retrait de l'aiguille. Pansement sec.",
          "Absence de complication per ou post-procédure.",
          "",
          "Conclusion :",
          `Infiltration sous guidage échographique ${isBursite ? `de la bursite ${espInfiltTxt}` : `de l'avant-pied ${piedSide}`} techniquement satisfaisante, sans complication.`,
          `Conseils de repos relatif pendant 48 heures ; ${isFem ? "patiente prévenue" : "patient prévenu"} d'une possible recrudescence douloureuse transitoire de 24 à 48 heures avant réévaluation en téléconsultation à un peu plus d'un mois.`,
          "",
          "Dr T. LEFEVRE"
        ].join("\\n");
      }

      // 21. BIOPSIE PERCUTANÉE SOUS CONTRÔLE SCANOGRAPHIQUE / ÉCHOGRAPHIQUE
      if (gType === "biopsie") {
        const isEchoBiopsie = /échograph|\\becho\\b/i.test(fullCtx) && !/scanner|scannograph|\\btdm\\b/i.test(fullCtx);
        const biopIndic = knownMotif
          ? `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif}${knownTerrain ? ` (${knownTerrain})` : ""}.`
          : `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${ev.title || "[<lésion à biopsier à préciser>]"}${refDoc ? ` (${adresseAccord.toLowerCase()} par ${refDoc})` : ""}.`;
        return [
          isEchoBiopsie
            ? "BIOPSIE PERCUTANÉE SOUS GUIDAGE ÉCHOGRAPHIQUE"
            : "BIOPSIE PERCUTANÉE SOUS CONTRÔLE SCANOGRAPHIQUE",
          "",
          `${patNom} : ${civNom}`,
          "",
          "Indication :",
          biopIndic,
          "Indication de prélèvements biopsiques à visée histologique.",
          "",
          "Technique - Résultats :",
          `Information ${isFem ? "de la patiente" : "du patient"}.`,
          "Installation adaptée en conditions d'asepsie chirurgicale stricte.",
          "Sous anesthésie [<locale / générale>].",
          `Repérage lésionnel sous ${isEchoBiopsie ? "échographie" : "scanner"} et choix d'un trajet sécurisé respectant les axes vasculo-nerveux.`,
          `Mise en place d'un système coaxial ${matNote || "[<Bonopty / Laredo / aiguille semi-automatique 14G–18G>]"} au contact de la cible et réalisation de [<3 à 5>] carottes biopsiques conditionnées en formol pour analyse anatomopathologique${/bactério|infect|spondylo/i.test(fullCtx) ? " et prélèvements dédiés pour bactériologie / mycobactériologie" : ""}.`,
          "Retrait du matériel. Pansement compressif sec.",
          "Contrôle de fin de procédure sans hématome ni complication immédiate.",
          "",
          "Conclusion :",
          "Biopsie percutanée techniquement satisfaisante, sans complication immédiate.",
          `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois pour communication des résultats anatomopathologiques.`,
          "",
          "Dr T. LEFEVRE",
          "Dr MP TALABARD"
        ].join("\\n");
      }

      // Par défaut / autres gestes (enrichi avec les données cliniques connues du dossier)
      return [
        `${ev.title || "Geste interventionnel sous contrôle scanner"}`,
        "",
        `${patNom} : ${civNom}`,
        "",
        "Indication:",
        `${patNom} de ${ageVal || "[<âge>]"} ans présentant ${knownMotif || "[<indication à préciser>]"}${knownTerrain ? ` (${knownTerrain})` : ""}.`,
        "",
        "",
        "Technique - Résultats:",
        `${patNom} précédemment ${vuAccord} en consultation et consultation d'anesthésie.`,
        "Informations du patient.",
        "Sous anesthésie [<générale / locale>].",
        "Installation en [<décubitus / procubitus>].",
        "Repérage lésionnel par scanner.",
        "",
        "",
        `Abord de la lésion sous contrôle scannographique et mise en place de ${matNote || "[<matériel à préciser>]"}`,
        "",
        "",
        "Ablation du matériel.",
        "Pansement sec. ",
        "Pas de complication au cours ou au décours du geste.",
        "",
        "",
        "Conclusion:",
        "Geste techniquement satisfaisant, sans complication immédiate.",
        "",
        "",
        isOnco
          ? `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois avec imagerie de contrôle. `
          : `${lePat} sera ${revuAccord} en téléconsultation à un peu plus d'un mois. `,
        "",
        "",
        "Dr T. LEFEVRE",
        "Dr MP TALABARD "
      ].join("\\n");
    }

    function stripTechnicalMaterialForCrh(txt) {
      if (!txt) return "";
      return String(txt)
        .replace(/\\b\\d+(?:[.,]\\d+)?\\s*(?:G|Gauge|Fr|French|mm|cm|mL|mg|W|watts?|minutes?|min|sec|secondes?|mGy(?:[.,]cm)?|°C)\\b/gi, "")
        .replace(/\\b(?:OsteoCool|IceRod|IceSphere|IceSeed|IceForce|IcePearl|Bonopty|Madison|Laredo|Kyphon|Confidence|Vertecem|Boston\\s+Scientific|Medtronic|Stryker|Galil|IGEA|Cliniporator)\\b/gi, "")
        .replace(/\\b(?:trocart\\s+coaxial|aiguille\\s+coaxiale|coaxial|bipolaire|monopolaire|DLP|PDL|hydrodissection\\s+au\\s+[^,.;]+|cycles?\\s+de\\s+congélation|décongélation\\s+active)\\b/gi, "")
        .replace(/\\bEVA\\s*[:=]?\\s*(\\d+\\s*\\/\\s*10)\\b/gi, "douleurs évaluées à $1")
        .replace(/\\bATB\\b/g, "antibiothérapie")
        .replace(/\\bATG\\b/g, "traitement antalgique")
        .replace(/\\bAINS\\b/g, "anti-inflammatoires")
        .replace(/\\bHBPM\\b/g, "anticoagulation préventive")
        .replace(/\\bPNO\\b/gi, "pneumothorax")
        .replace(/\\bTDM\\b/g, "scanner")
        .replace(/\\bCS\\b/g, "consultation")
        .replace(/\\s+,/g, ",")
        .replace(/,\\s*,+/g, ",")
        .replace(/^\\s*[,;:\\-–]+\\s*|\\s*[,;:\\-–]+\\s*$/g, "")
        .replace(/\\s{2,}/g, " ")
        .trim();
    }

    function capFirstLetter(s) {
      const str = String(s || "").trim();
      if (!str) return "";
      return str.charAt(0).toUpperCase() + str.slice(1);
    }

    function lowFirstLetter(s) {
      const str = String(s || "").trim();
      if (!str) return "";
      if (/^(?:IRM|TDM|TEP|RCP|HDJ|EVA|AINS|M\\.|Mme)\\b/.test(str)) return str;
      return str.charAt(0).toLowerCase() + str.slice(1);
    }

    function extractClinicalAnnotations(sEntry) {
      const result = {
        complications: [],
        recommandations: [],
        clinique: [],
        anapathNote: "",
        inferredEvoGlobale: ""
      };
      if (!sEntry) return result;

      // 1. Anatomopathologie (nettoyée des termes purement techniques d'aiguille)
      if (sEntry.anapath && sEntry.anapath.trim()) {
        const cleanAna = stripTechnicalMaterialForCrh(sEntry.anapath.trim()).replace(/[.]+$/, "").trim();
        if (cleanAna) result.anapathNote = cleanAna;
      }

      // 2. Analyse combinée des annotations saisies dans Remarques et Suivi CS (le champ Matériel est volontairement ignoré)
      const rawBlocks = [];
      if (sEntry.remarques && sEntry.remarques.trim()) rawBlocks.push(stripSheetSuiviPlaceholders(sEntry.remarques.trim()));
      // Les CR dictés (Écoute intelligente) et renvois Sheet ne sont jamais découpés en annotations : ils sont repris tels quels.
      const suiviSansDictes = stripSheetSuiviPlaceholders(
        String(sEntry.suivi_cs || "").split(/—\\s*CR de consultation dicté/)[0]
      );
      if (suiviSansDictes) rawBlocks.push(suiviSansDictes);

      const seenClauses = new Set();
      for (const block of rawBlocks) {
        const parts = String(block).split(/(?:\\r?\\n|[.;])+/);
        for (const rawPart of parts) {
          const trimmedRaw = rawPart.trim();
          if (!trimmedRaw || isSheetSuiviPlaceholderLine(trimmedRaw)) continue;

          // Détecter les préfixes explicites tapés par l'opérateur
          const isExplicitComp = /^\\s*(?:complications?|incidents?|événements?\\s+indésirables?)\\s*[:\\-–]/i.test(trimmedRaw);
          const isExplicitReco = /^\\s*(?:recommandations?|consignes?|conseils?|conduite\\s+à\\s+tenir|cat|suites?\\s+à\\s+donner|à\\s+prévoir)\\s*[:\\-–]/i.test(trimmedRaw);

          const strippedPrefix = trimmedRaw
            .replace(/^\\s*(?:complications?|incidents?|événements?\\s+indésirables?|recommandations?|consignes?|conseils?|conduite\\s+à\\s+tenir|cat|suites?\\s+à\\s+donner|à\\s+prévoir)\\s*[:\\-–]\\s*/i, "")
            .trim();

          const clean = stripTechnicalMaterialForCrh(strippedPrefix).replace(/[.]+$/, "").trim();
          if (!clean) continue;

          const dedupKey = clean.toLowerCase();
          if (seenClauses.has(dedupKey)) continue;
          seenClauses.add(dedupKey);

          // Ignorer les mentions "RAS" / "aucune complication" brutes tout en notant l'évolution favorable
          if (/^(?:ras|r\\.a\\.s\\.?|aucune?\\s+complication|pas\\s+de\\s+complication|suites?\\s+simples?|sans\\s+particularité|sans\\s+complication)$/i.test(clean)) {
            if (!result.inferredEvoGlobale) result.inferredEvoGlobale = "favorable";
            continue;
          }

          const hasNegatedComp = /\\b(?:sans|pas\\s+de|pas\\s+d'|absence\\s+de|absence\\s+d'|aucune?)\\s+(?:complication|incident|hématome|saignement|infection|déficit|douleur|fuite|récidive)/i.test(clean);
          const hasCompKeyword = !hasNegatedComp && (
            isExplicitComp ||
            /\\b(?:complication|incident|hématome|saignement|hémorrag|hémarthrose|fuite|infection|abcès|fièvre|fébricule|déficit|parésie|paralysie|paresthésie|hypoesthésie|dysesthésie|radiculalgie|sciatique|cruralgie|névralgie|brûlure|nécrose|pneumothorax|épanchement|malaise|vagal|allerg|intolérance|oedème|œdème|phlébite|thrombose|recrudescence\\s+douloureuse|douleurs?\\s+(?:rebelle|intense|aiguë|post[\\s\\-]?op)|récidive|échec)\\b/i.test(clean)
          );

          const hasRecoKeyword = isExplicitReco || /\\b(?:recommand|consigne|conseil|conduite\\s+à\\s+tenir|prévoir|à\\s+revoir|revoir|contrôle|surveillance|repos|appui|décharge|béquill|canne|attelle|orthèse|ceinture|corset|immobilisation|kiné|rééducation|physiothérapie|arrêt\\s+de\\s+travail|arrêt\\s+du?\\s+sport|reprise|eliquis|plavix|kard[eé]gic|anticoag|antiagrég|pansement|fils|glaçage|glace|ordonnance|traitement|antalgique|palier|anti-inflammatoire|antibiothérapie|rcp|adress)\\b/i.test(clean);

          if (hasCompKeyword && !isExplicitReco) {
            result.complications.push(lowFirstLetter(clean));
          } else if (hasRecoKeyword) {
            result.recommandations.push(lowFirstLetter(clean));
          } else {
            result.clinique.push(lowFirstLetter(clean));
          }

          if (/\\b(?:favorable|amélioration|soulagement|disparition|nette\\s+diminution|bonne\\s+évolution|très\\s+bon|satisfaisant|indolore|efficace)\\b/i.test(clean)) {
            result.inferredEvoGlobale = "favorable";
          } else if (/\\b(?:stationnaire|inchangé|stable)\\b/i.test(clean) && !result.inferredEvoGlobale) {
            result.inferredEvoGlobale = "stationnaire";
          } else if (/\\b(?:défavorable|aggravation|échec|persistance|rebelle)\\b/i.test(clean)) {
            result.inferredEvoGlobale = "marquée par la persistance de la symptomatologie";
          }
        }
      }
      return result;
    }

    function extractDictatedCrBlocks(rawText, fallbackIsoDate) {
      const txt = String(rawText || "");
      if (!/—\\s*CR de consultation dicté/i.test(txt)) return [];
      const parts = txt.split(/(?=—\\s*CR de consultation dicté[^\\n]*—)/i);
      const out = [];
      for (const p of parts) {
        const mHdr = p.match(/^—\\s*CR de consultation dicté([^\\n]*)—\\s*([\\s\\S]*)$/i);
        if (!mHdr) continue;
        const metaHdr = mHdr[1] || "";
        const body = (mHdr[2] || "").trim();
        if (!body) continue;
        let dateIso = String(fallbackIsoDate || "").slice(0, 10);
        const mDate = metaHdr.match(/(\\d{2})\\/(\\d{2})\\/(\\d{4})/);
        if (mDate) dateIso = `${mDate[3]}-${mDate[2]}-${mDate[1]}`;
        const mTime = metaHdr.match(/(\\d{1,2})h(\\d{2})/i);
        const sortKey = `${dateIso || "0000-00-00"}_${mTime ? mTime[1].padStart(2, "0") + mTime[2] : "0000"}`;
        out.push({ dateIso, sortKey, body });
      }
      return out;
    }

    function classifyDictatedCrKind(body) {
      const s = String(body || "");
      const hasPreopDecision = /(?:est retenue?|je retiens l['’]indication|accepte l['’]intervention|accepte cette prise en charge|je lui explique le déroulement du geste|envisagée le|programmée (?:le|sous)|indication d['’]un(?:e)?\\s+(?:cryo|radiofréquence|cimento|vissage|biopsie|infiltration|électrochimio))/i.test(s);
      const hasPostopSuivi = /(?:consultation(?: téléphonique)? de suivi|suivi post-thérapeutique|(?:un|deux|trois|\\d+)\\s+mois après (?:la |le |l['’])|dans les suites (?:de |du |d['’])[^.\\n]*(?:réalisé|alcoolisation|cimento|cryo|radiofréquence|vissage|ablation)|après ablation d['’]une|revu(?:e)?\\s+ce\\s+jour[^.\\n]*(?:après|post-)[\\s\\S]{0,60}(?:vissage|sacroplastie|cimento|cryo|radiofréquence|alcoolisation|ablation|geste))/i.test(s);
      if (hasPreopDecision && !hasPostopSuivi) return "preop";
      if (hasPostopSuivi && !hasPreopDecision) return "suivi";
      if (hasPreopDecision && hasPostopSuivi) return "preop";
      return "unknown";
    }

    function findDictatedConsultationCr(ev, mode, sEntry) {
      if (mode !== "preop" && mode !== "suivi") return "";
      const patNorm = normName(ev && ev.patient);
      const blocks = [];
      const seen = new Set();
      const addFrom = (rawText, fallbackIso) => {
        for (const b of extractDictatedCrBlocks(rawText, fallbackIso)) {
          const sig = `${b.dateIso}|${b.body.slice(0, 120)}`;
          if (seen.has(sig)) continue;
          seen.add(sig);
          blocks.push(b);
        }
      };

      if (sEntry && sEntry.suivi_cs) {
        addFrom(sEntry.suivi_cs, ev && ev.category === "cs" ? ev.isoDate : "");
      }
      if (patNorm) {
        for (const [k, v] of Object.entries(suiviBlocMap || {})) {
          if (!v || !v.suivi_cs) continue;
          const vPat = normName(v.patient_name || "");
          const keyPat = String(k).split("_")[1] || "";
          if (vPat === patNorm || keyPat === patNorm) {
            const keyIso = /^\\d{4}-\\d{2}-\\d{2}/.test(k) ? k.slice(0, 10) : (v.iso_date || "");
            addFrom(v.suivi_cs, keyIso);
          }
        }
        for (const c of (appData.Consultations || [])) {
          if (normName(c["Identité Patient"]) === patNorm && c["Remarques de suivi"]) {
            const cIso = parseFrDateToIso(c["Date"]) || "";
            addFrom(c["Remarques de suivi"], cIso);
          }
        }
      }
      if (!blocks.length) return "";
      blocks.sort((a, b) => a.sortKey.localeCompare(b.sortKey));

      if (ev && ev.category === "cs") {
        const sameDate = ev.isoDate ? blocks.filter(b => b.dateIso === ev.isoDate) : [];
        const picked = sameDate.length ? sameDate[sameDate.length - 1] : blocks[blocks.length - 1];
        return picked.body;
      }

      const isAvis = Boolean(ev && ev.source === "avis");
      const evIso = (!isAvis && ev && ev.isoDate && /^\\d{4}-\\d{2}-\\d{2}$/.test(ev.isoDate)) ? ev.isoDate : "";
      if (mode === "preop") {
        const cands = blocks.filter(b => {
          if (evIso && b.dateIso) return b.dateIso <= evIso;
          return classifyDictatedCrKind(b.body) !== "suivi";
        });
        const preopCands = cands.filter(b => classifyDictatedCrKind(b.body) !== "suivi");
        const list = preopCands.length ? preopCands : cands;
        if (list.length) return list[list.length - 1].body;
        return isAvis ? blocks[blocks.length - 1].body : "";
      }
      if (mode === "suivi") {
        const cands = blocks.filter(b => {
          const kind = classifyDictatedCrKind(b.body);
          if (evIso && b.dateIso) return b.dateIso > evIso && kind !== "preop";
          return kind === "suivi";
        });
        if (cands.length) return cands[cands.length - 1].body;
        return isAvis ? blocks[blocks.length - 1].body : "";
      }
      return "";
    }

    function findPatientInterventionDateAndAnesth(ev, prof) {
      const patNorm = normName(ev.patient);
      let dateHospit = (prof && prof.dateHospit) ? String(prof.dateHospit).trim() : "";
      if (!dateHospit && (ev.category === "acte" || ev.category === "biopsie") && ev.dateStr && /\\d{2}\\/\\d{2}\\/\\d{4}/.test(ev.dateStr)) {
        dateHospit = ev.dateStr;
      } else if ((ev.category === "acte" || ev.category === "biopsie") && ev.isoDate && /^\\d{4}-\\d{2}-\\d{2}$/.test(ev.isoDate)) {
        const [y, m, d] = ev.isoDate.split("-");
        dateHospit = `${d}/${m}/${y}`;
      }
      if (!dateHospit && patNorm) {
        for (const a of (appData.actes || [])) {
          if (normName(a["Identité Patient"]) === patNorm && /\\d{2}\\/\\d{2}\\/\\d{4}/.test(String(a["Date"] || ""))) {
            dateHospit = a["Date"];
            break;
          }
        }
      }
      if (!dateHospit && patNorm) {
        for (const b of (appData.Biopsies || [])) {
          if (normName(b["Identité Patient"]) === patNorm && /\\d{2}\\/\\d{2}\\/\\d{4}/.test(String(b["Date"] || ""))) {
            dateHospit = b["Date"];
            break;
          }
        }
      }
      const combined = `${prof.gesteRetenu || ""} ${prof.detailsProcedure || ""} ${ev.title || ""} ${ev.remarques || ""}`.toLowerCase();
      let anesth = "sous anesthésie locale ou générale selon le protocole retenu";
      if (/\\bag\\b|anesthésie générale/i.test(combined)) {
        anesth = "sous anesthésie générale";
      } else if (/\\bal\\b|anesthésie locale|sous locale/i.test(combined)) {
        anesth = "sous anesthésie locale";
      }
      let guidage = "sous guidage scanographique";
      if (/échograph|\\bécho\\b/i.test(combined)) {
        guidage = "sous guidage échographique";
      } else if (/scopie|allura/i.test(combined)) {
        guidage = "sous guidage scopique et scanographique";
      }
      return { dateHospit, anesth, guidage };
    }

    function buildPatientCrText(ev, mode) {
      if (mode === "cro") {
        return buildPatientCroText(ev);
      }
      const prof = inferPatientCrProfile(ev);
      const sEntry = getSuiviEntry(ev);
      // Lettres validées parfois stockées avec des « \\n » littéraux (échappés) : vrais retours à la ligne.
      const stripTrailingSig = (txt) => String(txt || "")
        .replace(/(?:\\\\r)?\\\\n/g, "\\n")
        .replace(/\\n\\s*Radiologie B\\s*[—-]\\s*Hôpital Cochin\\s*$/i, "")
        .replace(/\\n+\\s*Dr\\.?\\s+T(?:homas|\\.)?\\s+Lef[eè]vre[^\\n]*\\s*$/i, "")
        .trim();
      // Consultation dictée (Écoute intelligente) : le CR dicté, déjà rédigé selon la trame habituelle, prime
      // sur la trame générique (sauf lettre personnalisée du Dr Lefevre pour ce mode) — sur la fiche CS comme sur l'acte/biopsie.
      // Consultation : la lettre validée (pré-op ou suivi) est rendue quel que soit le mode affiché.
      if ((mode === "preop" || mode === "suivi") && ev.category === "cs") {
        // 1) lettre validée de CE mode ; 2) CR dicté de la consultation ; 3) seulement ensuite la lettre de l'autre mode
        // (sinon une ancienne lettre pré-op masquait le CR dicté d'une consultation de suivi).
        // Consultation de SUIVI dictée : son CR dicté est LE CR de cette fiche, quel que soit le bouton (Pré-op ou Suivi).
        const isCsSuivi = /suivi|post[\\s\\-]|contr[ôo]le/i.test(String(ev.title || "") + " " + String(ev.catActe || ""));
        if (isCsSuivi && !prof.customSuiviBody) {
          const dicteSuivi = findDictatedConsultationCr(ev, "suivi", sEntry);
          if (dicteSuivi) return stripTrailingSig(dicteSuivi);
        }
        const lettreMode = mode === "suivi" ? prof.customSuiviBody : prof.customPreopBody;
        if (lettreMode) return stripTrailingSig(String(lettreMode).replace("__DDN_CLAUSE__", ""));
        const dicteCs = findDictatedConsultationCr(ev, mode, sEntry);
        if (dicteCs) return stripTrailingSig(dicteCs);
        const lettreAutre = mode === "suivi" ? prof.customPreopBody : prof.customSuiviBody;
        if (lettreAutre) return stripTrailingSig(String(lettreAutre).replace("__DDN_CLAUSE__", ""));
      }
      const hasCustomForMode = (mode === "preop" && prof.customPreopBody) || (mode === "suivi" && prof.customSuiviBody);
      if ((mode === "preop" || mode === "suivi") && !hasCustomForMode) {
        const dicteBody = findDictatedConsultationCr(ev, mode, sEntry);
        if (dicteBody) {
          return stripTrailingSig(dicteBody);
        }
      }
      const ageAccord = prof.fem ? "âgée" : "âgé";
      const suiviAccord = prof.fem ? "suivie" : "suivi";
      const hospitAccord = prof.fem ? "hospitalisée" : "hospitalisé";
      const auPatient = prof.fem ? "à la patiente" : "au patient";
      const lePatient = prof.fem ? "la patiente" : "le patient";

      const isPureDiagBiopsie = String(prof.objectifs || "").trim() === "diagnostique" || /^biopsie/i.test(String(prof.gesteRetenu || "").trim());

      // Enrichissement ostéoarticulaire systématique : douleurs & impact / retentissement fonctionnel (hors biopsie purement diagnostique)
      let objEnrichi = prof.objectifs || "antalgique et fonctionnelle";
      if (!isPureDiagBiopsie && !/fonctionnel/i.test(objEnrichi) && !objEnrichi.includes("À préciser")) {
        if (objEnrichi === "antalgique") {
          objEnrichi = "antalgique et fonctionnelle";
        } else if (/^curative et antalgique$/i.test(objEnrichi)) {
          objEnrichi = "curative, antalgique et fonctionnelle";
        } else if (/antalgique/i.test(objEnrichi)) {
          objEnrichi = objEnrichi.replace(/antalgique/i, "antalgique et fonctionnelle");
        } else {
          objEnrichi = `antalgique, fonctionnelle et ${objEnrichi}`;
        }
      }

      let argsEnrichis = prof.arguments || "la symptomatologie douloureuse, le retentissement fonctionnel et le bilan d'imagerie";
      if (!isPureDiagBiopsie && !/fonctionnel|gêne|autonomie|marche/i.test(argsEnrichis) && !argsEnrichis.includes("À préciser")) {
        if (/doul/i.test(argsEnrichis)) {
          argsEnrichis = argsEnrichis.replace(/(symptomatologie douloureuse[^,]*|douleurs[^,]*|métatarsalgies[^,]*|gonalgies[^,]*|cervicalgies[^,]*)/i, "$1, le retentissement fonctionnel");
        } else {
          argsEnrichis = `la symptomatologie douloureuse, son retentissement fonctionnel et ${argsEnrichis}`;
        }
      }

      let benefEnrichis = prof.benefices || "soulagement des douleurs et d'amélioration du retentissement fonctionnel";
      if (!isPureDiagBiopsie && !/fonctionnel|marche|autonomie|appui/i.test(benefEnrichis) && !benefEnrichis.includes("À préciser")) {
        benefEnrichis = `${benefEnrichis} et d'amélioration du retentissement fonctionnel`;
      }

      const ann = extractClinicalAnnotations(sEntry);

      if (mode === "preop") {
        const extraClin = ann.clinique.length > 0 ? ` (${ann.clinique.join(", ")})` : "";
        const risquesEnrichis = ann.complications.length > 0
          ? `${prof.risques} (avec vigilance particulière concernant : ${ann.complications.join(", ")})`
          : prof.risques;
        if (prof.customPreopBody) {
          const neeLabelCustom = prof.fem ? "née" : "né";
          const ddnStrCustom = prof.ddn || "[<JJ/MM/AAAA>]";
          let customOut = prof.customPreopBody.replace("__DDN_CLAUSE__", `${neeLabelCustom} le ${ddnStrCustom}, `);
          return stripTrailingSig(customOut); // lettre rédigée = version finale, sans signature en bas
        }
        const masterForPreop = findPatientMasterRecord(ev.patient, ev.ipp);
        const combinedPreop = `${ev.title || ""} ${ev.remarques || ""} ${prof.motif || ""} ${prof.gesteRetenu || ""} ${masterForPreop ? (masterForPreop["Type d'Intervention / Suivi"] || "") + " " + (masterForPreop["Instructions & Remarques Cliniques"] || "") : ""}`;
        const gTypePreop = detectCroGestureType(ev, prof, sEntry);
        if (gTypePreop === "cryo_morton") {
          const isTelecs = /t[ée]l[ée]\\s*cs|t[ée]l[ée]consultation/i.test(combinedPreop);
          const introMode = isTelecs ? "J’ai eu ce jour en téléconsultation" : "J’ai reçu ce jour en consultation";
          const neeLabel = prof.fem ? "née" : "né";
          const ddnStr = prof.ddn || "[<JJ/MM/AAAA>]";
          const ddnClause = `, ${neeLabel} le ${ddnStr},`;
          const pronSujMaj = prof.fem ? "Elle" : "Il";
          const mSpacePre = combinedPreop.match(/\\b([1-4]\\s*[eè]me|[1-4]\\s*e|[1-4]\\s*er)\\s+espace\\s+inter[- ]?m[ée]tatarsien\\b/i)
            || combinedPreop.match(/\\b([1-4]\\s*[eè]me|[1-4]\\s*e|[1-4]\\s*er)\\s+espace\\b/i);
          let spaceTxt = mSpacePre ? mSpacePre[1].replace(/\\s+/g, "") : "3e";
          if (/^3/i.test(spaceTxt)) spaceTxt = "3e";
          else if (/^2/i.test(spaceTxt)) spaceTxt = "2e";
          const mSidePre = combinedPreop.match(/\\b(droit|gauche|bilat[ée]ral)\\b/i);
          const sideTxt = mSidePre ? mSidePre[1].toLowerCase() : "[<droit / gauche>]";
          const locMorton = /inter[- ]?m[ée]tatarsien/i.test(prof.motif || "")
            ? prof.motif.replace(/^un\\s+/i, "")
            : `névrome de Morton du ${spaceTxt} espace intermétatarsien du pied ${sideTxt}`;
          const linesMortonPreop = [
            "Cher confrère, chère consœur,",
            "",
            `${introMode} ${prof.civiliteNom}${ddnClause} pour un ${locMorton}${extraClin}.`,
            "",
            `Pour rappel, ${lePatient} présente des métatarsalgies invalidantes confirmées à l’imagerie, rebelles au traitement médical bien conduit (semelles orthopédiques et infiltration).`,
            "",
            "Une cryothérapie percutanée sous anesthésie locale est retenue en deuxième intention.",
            "",
            `Je lui explique le déroulement du geste et les risques, notamment de fracture de fatigue des têtes métatarsiennes (prévenue par un repos relatif et l’arrêt des sports à impact pendant 6 semaines). ${pronSujMaj} comprend ces informations et accepte l’intervention.`
          ];
          const hasAnticoagMorton = detectAnticoagAlert(`${ev.remarques || ""} ${masterForPreop ? (masterForPreop["Coordonnées / DDN"] || "") + " " + (masterForPreop["Instructions & Remarques Cliniques"] || "") : ""}`);
          if (hasAnticoagMorton) {
            linesMortonPreop.push("", buildAnticoagProtocolTextForEvent(ev, null));
          }
          if (ann.recommandations.length > 0) {
            linesMortonPreop.push("", `Consignes : ${ann.recommandations.join(" ; ")}.`);
          }
          linesMortonPreop.push(
            "",
            "Bien confraternellement,"
          );
          return linesMortonPreop.join("\\n");
        }
        const isTelecsGen = /t[ée]l[ée]\\s*cs|t[ée]l[ée]consultation/i.test(combinedPreop);
        const introModeGen = isTelecsGen ? "J’ai eu ce jour en téléconsultation" : "J’ai reçu ce jour en consultation";
        const neeLabelGen = prof.fem ? "née" : "né";
        const hasRealDdn = Boolean(prof.ddn && !prof.ddn.includes("[<"));
        const hasRealAge = Boolean(prof.age && !/à préciser|\\[<.*>\\]/i.test(String(prof.age)));
        const idClauseGen = hasRealDdn
          ? `, ${neeLabelGen} le ${prof.ddn},`
          : (hasRealAge ? `, ${ageAccord} de ${prof.age} ans,` : `, ${neeLabelGen} le [<JJ/MM/AAAA>],`);
        const motifClean = String(prof.motif || "[<motif clinique et lésionnel à préciser>]").trim();
        const motifIntro = /^(?:un|une|des|du|de\\s+la|de\\s+l['’])/i.test(motifClean)
          ? motifClean.replace(/^un\\s+/i, "d’un ").replace(/^une\\s+/i, "d’une ").replace(/^des\\s+/i, "de ").replace(/^du\\s+/i, "du ").replace(/^de\\s+/i, "de ")
          : `de ${motifClean}`;
        const terrainKnown = prof.terrain && !/à préciser|\\[<.*>\\]/i.test(String(prof.terrain));
        const rappelLine = terrainKnown
          ? `Pour rappel, ${lePatient} présente ${motifClean}, dans un contexte ${ctxDe(prof.terrain)}${extraClin}.`
          : `Pour rappel, ${lePatient} présente ${motifClean}${extraClin} (${argsEnrichis}).`;
        const { dateHospit: plannedDatePreop } = findPatientInterventionDateAndAnesth(ev, prof);
        const hasRcp = /\\brcp\\b/i.test(`${prof.terrain || ""} ${prof.arguments || ""} ${prof.gesteRetenu || ""}`);
        const propLine = hasRcp
          ? `Conformément à la RCP, une prise en charge par ${prof.gesteRetenu} est retenue à visée ${objEnrichi}.`
          : `Au regard de ${argsEnrichis}, une prise en charge par ${prof.gesteRetenu} est retenue à visée ${objEnrichi}.`;
        const dateAcceptClause = plannedDatePreop
          ? ` (programmée le ${plannedDatePreop})`
          : "";
        const pronSujGen = prof.fem ? "Elle" : "Il";
        const linesPreop = [
          "Cher confrère, chère consœur,",
          "",
          `${introModeGen} ${prof.civiliteNom}${idClauseGen} pour la prise en charge ${motifIntro}.`,
          "",
          `${rappelLine} ${propLine}`,
          "",
          `Je lui explique le déroulement du geste et les risques (notamment ${risquesEnrichis}). ${pronSujGen} comprend ces informations et accepte cette prise en charge${dateAcceptClause}.`
        ];
        const hasAnticoagForPreop = detectAnticoagAlert(`${ev.remarques || ""} ${masterForPreop ? (masterForPreop["Coordonnées / DDN"] || "") + " " + (masterForPreop["Instructions & Remarques Cliniques"] || "") : ""}`);
        if (hasAnticoagForPreop) {
          linesPreop.push("", buildAnticoagProtocolTextForEvent(ev, null));
        }
        if (ann.recommandations.length > 0) {
          linesPreop.push("", `Consignes : ${ann.recommandations.join(" ; ")}.`);
        }
        linesPreop.push(
          "",
          "Bien confraternellement,"
        );
        return linesPreop.join("\\n");
      }

      if (mode === "crh") {
        // Mode 3 : Compte Rendu d'Hospitalisation (CRH) — Concis, sans répétition, douleurs & impact fonctionnel, zéro matériel technique, sans signature finale
        const { dateHospit, anesth, guidage } = findPatientInterventionDateAndAnesth(ev, prof);
        const isUnknownVal = (v) => !v || /à préciser|\[<.*>\]/i.test(String(v));
        const ageChunk = !isUnknownVal(prof.age) ? `, ${prof.age} ans,` : " ([<âge>])";
        const dateChunk = dateHospit ? `le ${dateHospit}` : "le [<date>]";
        const rawGeste = !isUnknownVal(prof.gesteRealise)
          ? prof.gesteRealise
          : (prof.gesteRetenu || "[<geste réalisé à préciser>]");
        const gesteCourt = rawGeste
          .replace(/\\s+sous\\s+(?:guidage\\s+|contrôle\\s+)?(?:scanographique|scanner|échographique|échographie|scopique|anesthésie\\s+générale|anesthésie\\s+locale|AG|AL)(?:\\s+et\\s+sous\\s+[^,.)]+)?/gi, "")
          .replace(/\\s+en\\s+HDJ(?:\\s+radio\\s*B)?/gi, "")
          .trim();

        const terrainClause = !isUnknownVal(prof.terrain)
          ? ` sur un terrain de ${prof.terrain}`
          : "";
        const procContext = `${rawGeste} ${prof.detailsProcedure || ""}`;
        const isBiopsie = /biopsie/i.test(procContext);
        const isCimento = /cimento|vertébro/i.test(procContext);
        const isVissage = /vissage|ostéosynthèse/i.test(procContext);
        const isThermo = /cryo|radiofréquence|\\brf\\b|thermo|électrochimio|\\bect\\b|alcoolisation/i.test(procContext);

        let deroulementBase = `L'intervention s'est déroulée ${anesth} et ${guidage}, avec un contrôle d'imagerie final satisfaisant`;
        if (isBiopsie) {
          deroulementBase = `L'intervention s'est déroulée ${anesth} et ${guidage}, permettant la réalisation de prélèvements biopsiques ciblés`;
        } else if (isThermo && (isCimento || isVissage)) {
          deroulementBase = `L'intervention s'est déroulée ${anesth} et ${guidage}, avec une couverture satisfaisante de la lésion et une bonne stabilisation osseuse au contrôle final`;
        } else if (isCimento) {
          deroulementBase = `L'intervention s'est déroulée ${anesth} et ${guidage}, avec un remplissage satisfaisant par le ciment au contrôle final`;
        } else if (isVissage) {
          deroulementBase = `L'intervention s'est déroulée ${anesth} et ${guidage}, avec un bon positionnement de l'ostéosynthèse au contrôle final`;
        } else if (isThermo) {
          deroulementBase = `L'intervention s'est déroulée ${anesth} et ${guidage}, avec une couverture satisfaisante de la cible au contrôle final dans le respect des structures adjacentes`;
        }

        let deroulementEtSuites = "";
        if (ann.complications.length > 0) {
          const extraClinCrh = ann.clinique.length > 0 ? ` (${ann.clinique.join(", ")})` : "";
          deroulementEtSuites = `${deroulementBase}. Les suites ont été marquées par ${ann.complications.join(", ")}${extraClinCrh}.`;
        } else {
          const sansComp = isCimento ? ", sans fuite extra-osseuse ni complication per-opératoire." : ", sans complication per-opératoire.";
          const suitesTxt = ann.clinique.length > 0
            ? `Les suites immédiates sont simples (${ann.clinique.join(", ")}).`
            : `Les suites immédiates sont simples.`;
          deroulementEtSuites = `${deroulementBase}${sansComp} ${suitesTxt}`;
        }

        const impactCrh = isPureDiagBiopsie
          ? ""
          : (/doul/i.test(prof.motif) ? " avec retentissement fonctionnel" : " responsable de douleurs et d'un retentissement fonctionnel");

        const consignesList = [];
        for (const rec of ann.recommandations) {
          consignesList.push(`- ${capFirstLetter(rec)}`);
        }
        if (ann.anapathNote) {
          consignesList.push(`- Anatomopathologie : ${capFirstLetter(ann.anapathNote)}`);
        }
        consignesList.push(
          "- Repos relatif 48 heures et reprise progressive de l'appui / des activités selon la tolérance douloureuse",
          "- Pansement sec 48 heures (pas de fils à retirer) et traitement antalgique adapté"
        );
        if (/eliquis|plavix|kard[eé]gic|anticoag/i.test(prof.terrain + " " + (prof.detailsProcedure || "")) && !ann.recommandations.some(r => /eliquis|plavix|kard[eé]gic|anticoag/i.test(r))) {
          consignesList.push("- Reprise du traitement antithrombotique selon le protocole validé");
        }
        const isOncoCrh = isOncologicContext(ev, prof, sEntry);
        consignesList.push(
          isBiopsie && !isThermo && !isCimento && !isVissage
            ? "- Téléconsultation dédiée pour résultats anatomopathologiques"
            : (isOncoCrh
                ? "- Téléconsultation de suivi à un peu plus d'un mois (évaluation antalgique, fonctionnelle et imagerie de contrôle)"
                : "- Téléconsultation de suivi à un peu plus d'un mois (évaluation clinique antalgique et fonctionnelle, sans imagerie de contrôle)")
        );

        return [
          "Chère consœur, cher confrère,",
          "",
          `${prof.civiliteNom}${ageChunk} a été ${hospitAccord} ${dateChunk} pour ${gesteCourt} (${prof.motif}${impactCrh}${terrainClause}, à visée ${objEnrichi}).`,
          "",
          deroulementEtSuites,
          "",
          "Suites et consignes :",
          ...consignesList,
          "",
          "Bien confraternellement,"
        ].join("\\n");
      }

      // Mode 2 : Consultation de Suivi (rappel concis, sans détails techniques ni matériel, intégrant complications et recommandations)
      if (prof.customSuiviBody) {
        return stripTrailingSig(prof.customSuiviBody);
      }
      let indicInitSuivi = prof.indicationInitiale || "[indication initiale : douleurs et retentissement fonctionnel pré-opératoire à préciser]";
      if (!isPureDiagBiopsie && !/fonctionnel/i.test(indicInitSuivi) && !indicInitSuivi.includes("À préciser")) {
        indicInitSuivi += /doul/i.test(indicInitSuivi) ? " avec retentissement fonctionnel" : " responsable de douleurs et d'un retentissement fonctionnel";
      }
      const gesteSuiviCourt = String(prof.gesteRealise || "[nom de l'intervention / niveaux traités à préciser]")
        .replace(/\\s+sous\\s+(?:guidage\\s+|contrôle\\s+)?(?:scanographique|scanner|échographique|échographie|scopique|anesthésie\\s+générale|anesthésie\\s+locale|AG|AL)(?:\\s+et\\s+sous\\s+[^,.)]+)?/gi, "")
        .replace(/\\s+en\\s+HDJ(?:\\s+radio\\s*B)?/gi, "")
        .trim();

      const remOnlyAnn = extractClinicalAnnotations({ remarques: sEntry.remarques || "", suivi_cs: "", anapath: "" });
      const scsOnlyAnn = extractClinicalAnnotations({ remarques: "", suivi_cs: sEntry.suivi_cs || "", anapath: "" });

      let suitesRappelClause = "avec des suites simples";
      if (remOnlyAnn.complications.length > 0) {
        suitesRappelClause = `avec des suites marquées par ${remOnlyAnn.complications.join(", ")}`;
      } else if (prof.particularitesProcedurales) {
        suitesRappelClause = `marqué par ${prof.particularitesProcedurales}`;
      }

      const evoGlobale = ann.inferredEvoGlobale || prof.evolutionGlobale || "[favorable / défavorable / stationnaire à préciser]";
      const evoDetails = ann.clinique.length > 0
        ? ann.clinique.join(", ")
        : (prof.evolutionCliniqueDetails || "[évolution des douleurs et du retentissement fonctionnel : autonomie, mobilité, reprise des activités à préciser]");
      const compCibles = prof.complicationsCibles || "neurologique, infectieuse ou spécifique au geste";

      const compSuiviList = scsOnlyAnn.complications.length > 0 ? scsOnlyAnn.complications : remOnlyAnn.complications;
      const compSuiviClause = compSuiviList.length > 0
        ? `avec survenue de ${compSuiviList.join(", ")}`
        : `sans complication ${compCibles} intercurrente`;

      const isTeleSuivi = /t[ée]l[ée]\\s*cs|t[ée]l[ée]consultation/i.test(`${ev.title || ""} ${ev.remarques || ""}`);
      const introSuivi = isTeleSuivi ? "J’ai eu ce jour en téléconsultation de suivi" : "J’ai revu ce jour en consultation de suivi";
      const neeSuivi = prof.fem ? "née" : "né";
      const hasDdnSuivi = Boolean(prof.ddn && !prof.ddn.includes("[<"));
      const hasAgeSuivi = Boolean(prof.age && !/à préciser|\\[<.*>\\]/i.test(String(prof.age)));
      const idSuiviClause = hasDdnSuivi
        ? `, ${neeSuivi} le ${prof.ddn},`
        : (hasAgeSuivi ? `, ${ageAccord} de ${prof.age} ans,` : `, ${neeSuivi} le [<JJ/MM/AAAA>],`);
      const { dateHospit: dateGesteSuivi } = findPatientInterventionDateAndAnesth(ev, prof);
      const dateGesteSuiviClause = dateGesteSuivi ? ` le ${dateGesteSuivi}` : "";
      const gesteSuiviDe = gesteSuiviCourt.replace(/^le\\s+/i, "du ").replace(/^la\\s+/i, "de la ").replace(/^l\\'/i, "de l\\'").replace(/^(?!du\\s|de\\s)/i, "de ");

      const linesSuivi = [
        "Cher confrère, chère consœur,",
        "",
        `${introSuivi} ${prof.civiliteNom}${idSuiviClause} dans les suites ${gesteSuiviDe} réalisé${dateGesteSuiviClause} pour ${indicInitSuivi} (${suitesRappelClause}).`,
        "",
        `L’évolution clinique est ${evoGlobale} sur le plan douloureux et fonctionnel (${evoDetails}), ${compSuiviClause}.`
      ];

      if (ann.anapathNote) {
        linesSuivi.push("", `Anatomopathologie : ${ann.anapathNote}.`);
      }
      if (ann.recommandations.length > 0) {
        linesSuivi.push("", `Suite de la prise en charge : ${ann.recommandations.join(" ; ")}.`);
      } else if (prof.suitePriseEnCharge) {
        linesSuivi.push("", prof.suitePriseEnCharge);
      }

      linesSuivi.push(
        "",
        "Bien confraternellement,"
      );
      return linesSuivi.join("\\n");
    }

    function copyPatientCr(encodedMeta, mode, btnEl, clickEv, prefix = "") {
      if (clickEv) clickEv.stopPropagation();
      let meta = {};
      try {
        meta = JSON.parse(decodeURIComponent(encodedMeta));
      } catch (e) {}
      // Synchroniser immédiatement toute note en cours de saisie dans les champs ouverts de la carte avant de générer le CR
      const sKey = getSuiviKey(meta);
      const matEl = document.getElementById((prefix || "") + "mat-" + sKey);
      const remEl = document.getElementById((prefix || "") + "rem-" + sKey);
      const anaEl = document.getElementById((prefix || "") + "ana-" + sKey);
      const scsEl = document.getElementById((prefix || "") + "scs-" + sKey);
      if (matEl || remEl || anaEl || scsEl) {
        const cur = getSuiviEntry(meta);
        const domMat = matEl ? matEl.value.trim() : cur.materiel;
        const domRem = remEl ? remEl.value.trim() : cur.remarques;
        const domAna = anaEl ? anaEl.value.trim() : cur.anapath;
        const domScs = scsEl ? scsEl.value.trim() : cur.suivi_cs;
        if (domMat !== cur.materiel || domRem !== cur.remarques || domAna !== cur.anapath || domScs !== cur.suivi_cs) {
          saveSuiviFromDom(sKey, encodedMeta, prefix, false);
        }
      }
      const crText = buildPatientCrText(meta, mode);
      const doFeedback = () => {
        if (!btnEl) return;
        const origHtml = btnEl.getAttribute("data-orig-html") || btnEl.innerHTML;
        if (!btnEl.getAttribute("data-orig-html")) btnEl.setAttribute("data-orig-html", origHtml);
        btnEl.classList.add("copied");
        const copiedLbl = mode === "preop" ? "CR Pré-op copié" : (mode === "cro" ? "CR Opératoire copié" : (mode === "crh" ? "CRH copié" : "CR Suivi copié"));
        btnEl.innerHTML = `<span>✅ ${copiedLbl}</span>`;
        setTimeout(() => {
          btnEl.classList.remove("copied");
          btnEl.innerHTML = origHtml;
        }, 1500);
      };
      writeClipboardRich(crText).then(doFeedback).catch(() => {
        fallbackCopyText(clipboardCrlf(crText));
        doFeedback();
      });
    }

    function fallbackCopyText(text) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); } catch (_) {}
      document.body.removeChild(ta);
    }

    function toggleBlocNotes(boxDomId, ev) {
      if (ev) ev.stopPropagation();
      const boxEl = document.getElementById(boxDomId);
      const chevEl = document.getElementById("chev-" + boxDomId);
      if (!boxEl) return;
      const isOpen = boxEl.classList.toggle("open");
      if (isOpen) {
        openBlocNoteIds.add(boxDomId);
        if (chevEl) chevEl.textContent = "▾";
      } else {
        openBlocNoteIds.delete(boxDomId);
        if (chevEl) chevEl.textContent = "▸";
      }
    }


    // ===== Cadran « 📝 Mes notes patients RI » =====
    // Notes libres par patient (non incluses dans les CR), stockées dans suivi_bloc sous la clé « pnote~<nom normalisé> »
    // et synchronisées via save_suivi. patient_name/ipp restent VIDES pour que le serveur n'écrive rien dans le Sheet
    // et que ces notes ne se mélangent jamais aux notes de bloc (matériel / remarques) des fiches.
    // Champs réutilisés : materiel = nom affiché, anapath = IPP, remarques = texte de la note.
    const PNOTE_PREFIX = "pnote~";
    const STORAGE_PNOTES_OPEN = "cochin_pnotes_open_v1";

    function getPatientNoteByNorm(norm) {
      if (!norm) return null;
      const e = suiviBlocMap[PNOTE_PREFIX + norm];
      return (e && String(e.remarques || "").trim()) ? e : null;
    }

    function listPatientNotes() {
      return Object.keys(suiviBlocMap)
        .filter(k => k.indexOf(PNOTE_PREFIX) === 0 && suiviBlocMap[k] && String(suiviBlocMap[k].remarques || "").trim())
        .map(k => Object.assign({ norm: k.slice(PNOTE_PREFIX.length) }, suiviBlocMap[k]))
        .sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
    }

    function getPnotePatientIndex() {
      const idx = {};
      const add = (name, ipp) => {
        const n = normName(name);
        if (!n || n.length < 3) return;
        const cleanIpp = String(ipp || "").replace(/[^0-9]/g, "");
        if (!idx[n]) idx[n] = { name: String(name).trim(), ipp: "" };
        if (cleanIpp.length >= 7 && !idx[n].ipp) idx[n].ipp = cleanIpp;
      };
      try {
        (appData.Data || []).forEach(r => add(r["Identité Patient"], r["N° Dossier / IPP"]));
        ["actes", "Biopsies", "Consultations"].forEach(tab => (appData[tab] || []).forEach(r => add(r["Identité Patient"], r["N° Dossier / IPP"])));
      } catch (_) {}
      return idx;
    }

    function getNextEventForPatient(norm) {
      try {
        const today = dateToIso(new Date());
        return getAllTimedEvents()
          .filter(ev => ["acte", "biopsie", "cs"].includes(ev.category) && normName(ev.patient) === norm && (ev.isoDate || "") >= today)
          .sort((a, b) => String(a.isoDate).localeCompare(String(b.isoDate)))[0] || null;
      } catch (_) { return null; }
    }

    function renderPatientNotesPanel(force) {
      const panel = document.getElementById("pnotes-panel");
      if (!panel) return;
      if (!force && panel.contains(document.activeElement)) return; // ne pas effacer une saisie en cours
      const notes = listPatientNotes();
      const isOpen = localStorage.getItem(STORAGE_PNOTES_OPEN) !== "0";
      const idx = getPnotePatientIndex();
      const datalist = Object.values(idx)
        .sort((a, b) => a.name.localeCompare(b.name, "fr"))
        .map(p => `<option value="${escHtmlAttr(p.name)}">${p.ipp ? escHtmlAttr(p.ipp) : ""}</option>`).join("");
      const itemsHtml = notes.length ? notes.map(n => {
        const nextEv = getNextEventForPatient(n.norm);
        const upd = n.updated_at ? new Date(n.updated_at).toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit" }) : "";
        const meta = [
          n.anapath ? `IPP ${escHtmlAttr(n.anapath)}` : "",
          nextEv ? `📅 ${escHtmlAttr(nextEv.dateStr || nextEv.isoDate)} · ${escHtmlAttr(nextEv.title || nextEv.badgeLabel || "")}` : "",
          upd ? `modifiée le ${upd}` : ""
        ].filter(Boolean).join(" • ");
        return `
          <div class="pnote-item" id="pnote-item-${n.norm}">
            <div class="pnote-top">
              <span class="pnote-name">📝 ${escHtmlAttr(n.materiel || n.norm)}</span>
              <button type="button" class="pnote-del" title="Supprimer la note" onclick="deletePatientNote('${n.norm}')">🗑️</button>
            </div>
            ${meta ? `<div class="pnote-meta">${meta}</div>` : ""}
            <textarea class="pnotes-input" rows="3" id="pnote-ta-${n.norm}" onchange="editPatientNote('${n.norm}', this.value)">${escHtmlAttr(n.remarques)}</textarea>
            <div class="pnote-status" id="pnote-status-${n.norm}"></div>
          </div>`;
      }).join("") : `<div class="empty-state" style="padding:10px;">Aucune note pour l'instant.</div>`;
      panel.innerHTML = `
        <div class="pnotes-card ${isOpen ? "open" : ""}" id="pnotes-card">
          <div class="pnotes-head" onclick="togglePatientNotesPanel()">
            <span><span class="pnotes-head-title">📝 Mes notes patients RI</span><span class="pnotes-head-count">${notes.length}</span></span>
            <span id="pnotes-chev">${isOpen ? "▾" : "▸"}</span>
          </div>
          <div class="pnotes-body">
            <div class="pnotes-add">
              <input type="text" class="pnotes-input" id="pnotes-new-pat" list="pnotes-patlist" placeholder="Patient (nom, choisir dans la liste)…" autocomplete="off" />
              <datalist id="pnotes-patlist">${datalist}</datalist>
              <textarea class="pnotes-input" id="pnotes-new-txt" rows="2" placeholder="Note (à rappeler, à vérifier, IRM à demander, appeler le patient…)"></textarea>
              <button type="button" class="pnotes-add-btn" onclick="addPatientNoteFromForm()">＋ Ajouter la note</button>
            </div>
            ${itemsHtml}
          </div>
        </div>`;
    }

    function togglePatientNotesPanel() {
      const card = document.getElementById("pnotes-card");
      if (!card) return;
      const open = card.classList.toggle("open");
      localStorage.setItem(STORAGE_PNOTES_OPEN, open ? "1" : "0");
      const chev = document.getElementById("pnotes-chev");
      if (chev) chev.textContent = open ? "▾" : "▸";
    }

    async function savePatientNoteEntry(norm, text, displayName, ipp) {
      const key = PNOTE_PREFIX + norm;
      const cur = suiviBlocMap[key] || {};
      const entry = {
        suivi_key: key,
        patient_name: "",
        ipp: "",
        category: "pnote",
        row: 0,
        materiel: displayName || cur.materiel || norm,
        remarques: String(text || "").trim().slice(0, 5000),
        anapath: ipp || cur.anapath || "",
        suivi_cs: "",
        updated_at: new Date().toISOString()
      };
      suiviBlocMap[key] = entry;
      try { localStorage.setItem(STORAGE_SUIVI_KEY, JSON.stringify(suiviBlocMap)); } catch (_) {}
      const statusEl = document.getElementById("pnote-status-" + norm);
      if (!localStorage.getItem(STORAGE_PIN_KEY)) {
        if (statusEl) statusEl.textContent = "✓ Enregistrée (local)";
        return;
      }
      if (statusEl) statusEl.textContent = "⏳ Synchronisation…";
      try {
        const res = await callApi("save_suivi", { entry: entry });
        const el = document.getElementById("pnote-status-" + norm);
        if (el) el.textContent = (res && res.status === "ok") ? "✓ Synchronisée" : "✓ Enregistrée (local)";
      } catch (_) {
        const el = document.getElementById("pnote-status-" + norm);
        if (el) el.textContent = "✓ Enregistrée (local)";
      }
    }

    function refreshAgendaAfterPnote() {
      if (currentTab === "agenda") renderCalendar();
      renderPatientNotesPanel(true);
    }

    function addPatientNoteFromForm() {
      const patEl = document.getElementById("pnotes-new-pat");
      const txtEl = document.getElementById("pnotes-new-txt");
      const rawName = String(patEl && patEl.value || "").trim();
      const txt = String(txtEl && txtEl.value || "").trim();
      if (!rawName) { if (patEl) patEl.focus(); return; }
      if (!txt) { if (txtEl) txtEl.focus(); return; }
      const idx = getPnotePatientIndex();
      let norm = normName(rawName);
      let info = idx[norm];
      if (!info) {
        const digits = rawName.replace(/[^0-9]/g, "");
        const hit = Object.entries(idx).find(([k, v]) => (digits.length >= 7 && v.ipp === digits) || (norm.length >= 4 && k.indexOf(norm) !== -1));
        if (hit) { norm = hit[0]; info = hit[1]; }
      }
      if (!norm) return;
      const today = new Date().toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit" });
      const existing = getPatientNoteByNorm(norm);
      const line = `${today} — ${txt}`;
      const fullText = existing ? `${String(existing.remarques).trim()}\\n${line}` : line;
      savePatientNoteEntry(norm, fullText, (info && info.name) || (existing && existing.materiel) || rawName, (info && info.ipp) || "");
      if (patEl) patEl.value = "";
      if (txtEl) txtEl.value = "";
      if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
      refreshAgendaAfterPnote();
    }

    function editPatientNote(norm, value) {
      savePatientNoteEntry(norm, value, "", "");
      if (currentTab === "agenda") renderCalendar(); // le cadran n'est pas redessiné tant que la saisie est en cours
    }

    function deletePatientNote(norm) {
      const e = suiviBlocMap[PNOTE_PREFIX + norm];
      if (!e) return;
      if (!confirm(`Supprimer la note de ${e.materiel || norm} ?`)) return;
      savePatientNoteEntry(norm, "", "", "");
      refreshAgendaAfterPnote();
    }

    function openPatientNoteInPanel(norm, clickEv) {
      if (clickEv) clickEv.stopPropagation();
      const card = document.getElementById("pnotes-card");
      if (card && !card.classList.contains("open")) togglePatientNotesPanel();
      const item = document.getElementById("pnote-item-" + norm);
      if (!item) return;
      item.scrollIntoView({ behavior: "smooth", block: "center" });
      item.classList.add("flash");
      setTimeout(() => item.classList.remove("flash"), 1600);
    }

    function renderPatientNoteLine(ev) {
      const norm = normName(ev && ev.patient);
      const n = getPatientNoteByNorm(norm);
      if (!n) return "";
      return `<div class="pnote-ev-line" title="Voir / modifier la note" onclick="openPatientNoteInPanel('${norm}', event)">📝 ${escHtmlAttr(n.remarques)}</div>`;
    }

    function getMaterialChoicesForEvent(ev, prof) {
      const ctx = `${ev.title || ""} ${ev.remarques || ""} ${prof.gesteRetenu || ""} ${prof.gesteRealise || ""} ${prof.motif || ""}`.toLowerCase();
      if (ev.category === "biopsie" || /^biopsie/i.test(String(ev.title || "").trim()) || /biopsie/i.test(ctx)) {
        return ["14G", "18G", "Bonopty 13G", "Laredo 11G", "Madison 13G", "Tru-Cut 14G", "Tru-Cut 16G", "Tru-Cut 18G"];
      }
      if (/morton/i.test(ctx)) {
        return ["Ice seed Cx 10", "Ice seed CX 175", "Ice seed", "30s 5% 3 min 30%", "30s 5% 2min30 30%", "30s 5% 4 min 30%", "30s 5% 3min 20%"];
      }
      if (/\\bect\\b|électrochimio/i.test(ctx)) {
        return ["18G 20cm 20mm", "17G 16cm 40mm", "17G 16cm 20mm", "17G 12cm 30mm", "17G 12cm 20mm", "15G 16cm 30mm", "15G 16cm 20mm", "EPSA"];
      }
      if (/desmo[ïi]de|cryo/i.test(ctx)) {
        return ["Ice Force", "Ice Rod", "V probe 2.4", "V probe 3.8", "RS 17", "Cycle 10-10", "Ice seed Cx 10"];
      }
      if (/ostéome\\s+ostéo[ïi]de|\\boo\\b|chondroblastome|ostéoblastome/i.test(ctx)) {
        return ["Covidien 10-150", "Covidien 7-150", "Covidien 20-150", "Covidien 7-140", "Covidien 7-100", "6 min 90°", "6 min 85°", "6min 80°", "3-3min 90°", "carbodissection épidurale", "hydrodissection intra-articulaire"];
      }
      if (/rfna|génicul|neurolyse|rhizolyse|test\\s+anesth|fémoro/i.test(ctx)) {
        return ["Venom 20G", "90sx 80°", "60sx2 60°", "120sx2 42°"];
      }
      if (/cimento|vertébro|vissage|sacroplastie|osteocool/i.test(ctx)) {
        return ["Vertébroplastie", "Vissage cimenté (Scanner)", "Vissage cimenté (Scopie Allura)", "Vissage + cryo", "OsteoCool", "Covidien 10-150"];
      }
      return ["Covidien 10-150", "Covidien 7-150", "Ice Force", "Ice Rod", "V probe 2.4", "Ice seed Cx 10", "Venom 20G", "18G 20cm 20mm", "14G", "18G"];
    }

    function appendMaterialChoice(inputDomId, choiceText, sKey, safeEvMeta, prefix, clickEv) {
      if (clickEv) clickEv.stopPropagation();
      const el = document.getElementById(inputDomId);
      if (!el) return;
      const cur = el.value.trim();
      if (!cur) {
        el.value = choiceText;
      } else if (!cur.toLowerCase().includes(choiceText.toLowerCase())) {
        el.value = `${cur} • ${choiceText}`;
      }
      saveSuiviFromDom(sKey, safeEvMeta, prefix, false);
    }

    function renderBlocNotesHtml(ev, prefix = "") {
      const sKey = getSuiviKey(ev);
      const sEntry = getSuiviEntry(ev);
      const prof = inferPatientCrProfile(ev);
      const defMode = getDefaultCrModeForCard(ev, prof);
      const matChoices = getMaterialChoicesForEvent(ev, prof);
      const hasSaved = Boolean(
        (sEntry.materiel && sEntry.materiel.trim()) ||
        (sEntry.remarques && sEntry.remarques.trim()) ||
        (sEntry.anapath && sEntry.anapath.trim()) ||
        (sEntry.suivi_cs && sEntry.suivi_cs.trim())
      );
      const safeEvMeta = encAttrJson(({
        row: ev.row || 0,
        patient: ev.patient,
        ipp: ev.ipp,
        isoDate: ev.isoDate,
        dateStr: ev.dateStr,
        category: ev.category,
        source: ev.source || "",
        title: ev.title,
        remarques: ev.remarques,
        catActe: ev.catActe
      }));
      const boxDomId = `${prefix}box-${sKey}`;
      const matInputId = `${prefix}mat-${sKey}`;
      const matListId = `${prefix}matlist-${sKey}`;
      const isOpen = openBlocNoteIds.has(boxDomId);
      const chipsHtml = matChoices.map(c =>
        `<button type="button" class="mat-chip" onclick="appendMaterialChoice('${matInputId}', '${escHtmlAttr(c)}', '${sKey}', '${safeEvMeta}', '${prefix}', event)">+ ${escHtmlAttr(c)}</button>`
      ).join("");
      const datalistHtml = `<datalist id="${matListId}">${matChoices.map(c => `<option value="${escHtmlAttr(c)}"></option>`).join("")}</datalist>`;
      const masterRec = findPatientMasterRecord(ev.patient, ev.ipp);
      const hasAnticoagAlert = Boolean(detectAnticoagAlert(`${ev.remarques || ""} ${masterRec ? (masterRec["Coordonnées / DDN"] || "") + " " + (masterRec["Instructions & Remarques Cliniques"] || "") : ""}`));
      return `
        <div class="bloc-toggle-row" onclick="event.stopPropagation()">
          <label class="orbis-ok ${sEntry.orbis_ok ? "checked" : ""}" title="Cocher quand le CR est validé sur Orbis" onclick="event.stopPropagation()"><input type="checkbox" ${sEntry.orbis_ok ? "checked" : ""} onchange="toggleOrbisOk('${sKey}', '${safeEvMeta}', '${prefix}', this, event)"><span>CR Orbis</span></label>
          ${sEntry.cr_valide ? `<span class="cr-valide-badge" title="CR validé collé dans « CR consultation » (Drive) — ${escHtmlAttr(sEntry.cr_valide)}">✅ CR validé</span>` : ""}
          <button type="button" class="bloc-toggle-btn ${hasSaved ? "has-saved" : ""}" id="btn-${boxDomId}" onclick="toggleBlocNotes('${boxDomId}', event)">
            <span>Notes</span>
            <span id="${prefix}btnbadge-${sKey}" style="font-size:10px;">${hasSaved ? "✓" : ""}</span>
            <span id="chev-${boxDomId}">${isOpen ? "▾" : "▸"}</span>
          </button>
          <button type="button" class="bloc-toggle-btn cr-btn ${defMode === "cro" ? "cr-primary" : ""}" onclick="copyPatientCr('${safeEvMeta}', 'cro', this, event, '${prefix}')" title="Copier le Compte Rendu Opératoire adapté au geste">
            <span>🔪 CR Opératoire</span>
          </button>
          <button type="button" class="bloc-toggle-btn cr-btn ${defMode === "preop" ? "cr-primary" : ""}" onclick="copyPatientCr('${safeEvMeta}', 'preop', this, event, '${prefix}')" title="Copier le compte rendu de consultation préopératoire">
            <span>📋 CR Pré-op</span>
          </button>
          <button type="button" class="bloc-toggle-btn cr-btn ${defMode === "suivi" ? "cr-primary" : ""}" onclick="copyPatientCr('${safeEvMeta}', 'suivi', this, event, '${prefix}')" title="Copier le compte rendu de consultation de suivi">
            <span>📋 CR Suivi</span>
          </button>
          <button type="button" class="bloc-toggle-btn cr-btn ${defMode === "crh" ? "cr-primary" : ""}" onclick="copyPatientCr('${safeEvMeta}', 'crh', this, event, '${prefix}')" title="Copier le Compte Rendu d'Hospitalisation (CRH)">
            <span>📋 CRH</span>
          </button>
          <button type="button" class="bloc-toggle-btn cr-btn" style="background:#ECFDF5; color:#047857; border-color:#6EE7B7; font-weight:800;" onclick="copyPatientOrdonnance('${safeEvMeta}', this, event)" title="Copier l'ordonnance d'antalgiques type : Paracétamol, Kétoprofène, Mopral, Izalgi">
            <span>💊 Ordonnance</span>
          </button>
          ${needsKineOrdonnance(ev) ? `<button type="button" class="bloc-toggle-btn cr-btn" style="background:#F5F3FF; color:#6D28D9; border-color:#C4B5FD; font-weight:800;" onclick="copyPatientKine('${safeEvMeta}', this, event)" title="Copier l'ordonnance de kinésithérapie"><span>🏃 Kiné</span></button>` : ""}
          ${isEctEvent(ev) ? `<button type="button" class="bloc-toggle-btn cr-btn" style="background:#EFF6FF; color:#1D4ED8; border-color:#93C5FD; font-weight:800;" onclick="copyPatientBleoEct('${safeEvMeta}', this, event)" title="Ordonnance Bléomycine 15 mg/m² (max 30 mg) + mail à la pharmacie (Dr Brandely-Piat)"><span>💉 Bléo ECT</span></button>` : ""}
          ${hasAnticoagAlert ? `<button type="button" class="bloc-toggle-btn cr-btn" style="background:#FEF2F2; color:#B91C1C; border-color:#FCA5A5; font-weight:800;" onclick="copyPatientAnticoag('${safeEvMeta}', this, event)" title="Copier les consignes d'arrêt des anticoagulants"><span>🩸 Anticoag</span></button>` : ""}
        </div>
        <div class="bloc-notes-box ${isOpen ? "open" : ""}" id="${boxDomId}" onclick="event.stopPropagation()">
          <div class="mat-chips-row">${chipsHtml}</div>
          <input type="text" class="bloc-input" id="${matInputId}" list="${matListId}" value="${escHtmlAttr(sEntry.materiel)}" placeholder="Matériel utilisé (inclus au CR Opératoire, exclu du CRH)..." onchange="saveSuiviFromDom('${sKey}', '${safeEvMeta}', '${prefix}', false)" />
          ${datalistHtml}
          <textarea rows="2" class="bloc-input" id="${prefix}rem-${sKey}" placeholder="Remarques, complications ou consignes (inclus au CR)..." onchange="saveSuiviFromDom('${sKey}', '${safeEvMeta}', '${prefix}', false)">${escHtmlAttr(sEntry.remarques)}</textarea>
          <textarea rows="2" class="bloc-input" id="${prefix}ana-${sKey}" placeholder="Biopsie / Anatomopathologie (inclus au CR)..." onchange="saveSuiviFromDom('${sKey}', '${safeEvMeta}', '${prefix}', false)">${escHtmlAttr(sEntry.anapath)}</textarea>
          <textarea rows="2" class="bloc-input" id="${prefix}scs-${sKey}" placeholder="Suivi clinique & recommandations CS (inclus au CR)..." onchange="saveSuiviFromDom('${sKey}', '${safeEvMeta}', '${prefix}', false)">${escHtmlAttr(sEntry.suivi_cs)}</textarea>
          <div class="bloc-save-row" style="justify-content:flex-end; gap:8px;">
            <span class="bloc-save-status" id="${prefix}status-${sKey}"></span>
            <button type="button" class="bloc-save-btn" onclick="saveSuiviFromDom('${sKey}', '${safeEvMeta}', '${prefix}', true)">OK</button>
          </div>
        </div>
      `;
    }

    function renderEventCard(ev, showDate = false, inSuiviTab = false) {
      if (ev.category === "marie-garde") {
        const shortRem = ev.remarques && ev.remarques.length <= 50 ? ev.remarques : "";
        return `
          <div class="event-card type-marie-garde">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
              <div style="display:flex; align-items:center; gap:6px; min-width:0;">
                <span class="event-time-badge" style="background:#DB2777; color:#FFF; border-color:#BE185D; font-size:9.5px; padding:1px 6px;">${showDate ? `${ev.dateStr} · ` : ""}${ev.horaire}</span>
                <span class="marie-ev-title" style="white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${ev.title}</span>
              </div>
              <span class="pill pill-marie">${ev.badgeLabel}</span>
            </div>
            ${shortRem ? `<div class="marie-ev-rem">${shortRem}</div>` : ""}
          </div>
        `;
      }
      if (ev.category === "mail-rdv") {
        const shortDocRdv = formatShortDoc(ev.medecin);
        const safeUrl = ev.url && /^https?:\/\//i.test(String(ev.url).trim()) ? escHtmlAttr(String(ev.url).trim()) : "";
        return `
          <div class="event-card type-mail-rdv">
            <div class="event-top">
              <span class="event-time-badge">${showDate ? `${ev.dateStr} · ` : ""}${ev.horaire}</span>
              <div style="display:flex; align-items:center; gap:6px;">
                ${safeUrl ? `<a href="${safeUrl}" target="_blank" rel="noopener" onclick="event.stopPropagation()" class="pill" style="background:#0284C7; color:#FFF; text-decoration:none; font-weight:800;">🎥 Rejoindre Visio ↗</a>` : ""}
                <span class="pill pill-mail-rdv">${ev.badgeLabel}</span>
              </div>
            </div>
            <div class="event-patient"><span>${ev.title}</span></div>
            <div class="event-title">${ev.patient}</div>
            ${ev.lieu ? `<div class="event-meta"><span>${ev.lieu}</span>${shortDocRdv ? `<span class="doc-tag">${shortDocRdv}</span>` : ""}</div>` : ""}
            ${ev.remarques ? `<div class="mail-ev-rem">${ev.remarques}</div>` : ""}
          </div>
        `;
      }

      const master = findPatientMasterRecord(ev.patient, ev.ipp);
      const combinedNotes = `${ev.remarques || ""} ${master ? master["Coordonnées / DDN"] + " " + master["Instructions & Remarques Cliniques"] : ""}`;
      const anticoag = detectAnticoagAlert(combinedNotes);
      const pillClass =
        ev.category === "acte" ? "pill-acte" :
        ev.category === "biopsie" ? "pill-biopsie" :
        ev.category === "cs" ? "pill-cs" : "pill-img";

      const safePatientAttr = encAttrJson(({ name: ev.patient, ipp: ev.ipp }));
      const shortDoc = formatShortDoc(ev.medecin);
      const isTlDoc = /\bTL\b/.test(shortDoc);
      const shortLieu = formatShortLieu(ev);

      // Bilans diagnostiques & CS Anesthésie (catégorie "img") : affichage compact en petit de façon générale
      if (ev.category === "img") {
        return `
          <div class="event-card type-img type-img-compact" onclick="openPatientModal('${safePatientAttr}')">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
              <div style="display:flex; align-items:center; gap:5px; min-width:0; flex:1;">
                <span class="event-time-badge" style="font-size:10px; padding:1px 6px; flex-shrink:0;">${showDate ? `${ev.dateStr} · ` : ""}${ev.horaire}</span>
                ${shortDoc ? `<span class="doc-tag ${isTlDoc ? "is-tl" : ""}" style="font-size:9.5px; padding:0 5px; flex-shrink:0;">${shortDoc}</span>` : ""}
                <span style="font-size:11.5px; font-weight:800; color:var(--text); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${ev.patient}</span>
                ${ev.title ? `<span style="font-size:11px; color:var(--text-muted); font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">— ${ev.title}</span>` : ""}
              </div>
              <div style="display:flex; align-items:center; gap:4px; flex-shrink:0;">
                ${ev.ipp && ev.ipp !== "Non spécifié" ? `<span class="event-ipp" style="font-size:9.5px; padding:0 5px;">${ev.ipp}</span>` : ""}
                <span class="pill ${pillClass}" style="font-size:8.5px; padding:1px 6px;">${ev.badgeLabel}</span>
              </div>
            </div>
          </div>
        `;
      }

      // Pour les consultations : éviter de répéter "Consultation spécialisée" ou "Téléconsultation de suivi" puisque le badge indique déjà CS ou Télécs
      const isGenericCsTitle = ev.category === "cs" && /^(télé)?consultation\s*(spécialisée|de suivi|pré-interventionnelle|\/\s*cs)?$/i.test(String(ev.title || "").trim());
      const mainLine = isGenericCsTitle ? (ev.remarques || ev.title) : ev.title;
      const subLine = isGenericCsTitle ? "" : (ev.remarques || "");
      const safeTitleSlug = normName(ev.title || "").slice(0, 8);
      const cardPrefix = `${inSuiviTab ? "suivi" : (currentTab || "ev")}-${ev.category || "ev"}-${ev.row || 0}-${safeTitleSlug}-`;

      return `
        <div class="event-card type-${ev.category}" onclick="openPatientModal('${safePatientAttr}')">
          <div class="event-top">
            <div style="display:flex; align-items:center; gap:6px;">
              <span class="event-time-badge">${showDate ? `${ev.dateStr} · ` : ""}${ev.horaire}</span>
              ${shortDoc ? `<span class="doc-tag ${isTlDoc ? "is-tl" : ""}">${shortDoc}</span>` : ""}
              ${shortLieu ? `<span style="font-size:10.5px; color:var(--text-muted); font-weight:600;">${shortLieu}</span>` : ""}
            </div>
            <span class="pill ${pillClass}">${ev.badgeLabel === "Consult" ? "CS" : ev.badgeLabel}</span>
          </div>
          <div class="event-patient">
            <span>${ev.patient}</span>
            ${ev.ipp && ev.ipp !== "Non spécifié" ? `<span class="event-ipp">${ev.ipp}</span>` : ""}
          </div>
          ${mainLine ? `<div class="event-title">${mainLine}</div>` : ""}
          ${subLine ? `<div style="font-size:11px; color:var(--text-muted); margin-top:3px;">${subLine}</div>` : ""}
          ${renderPatientNoteLine(ev)}
          ${renderBlocNotesHtml(ev, cardPrefix)}
        </div>
      `;
    }

    function setAgendaScope(scope) {
      agendaScope = scope;
      if (scope === "mine" || scope === "all") {
        activiteScope = scope;
      }
      document.getElementById("scope-btn-mine")?.classList.toggle("scope-active", scope === "mine");
      document.getElementById("scope-btn-all")?.classList.toggle("scope-active", scope === "all");
      syncActiviteControls();
      updateKpis();
      renderCalendar();
    }

    function setCalendarView(v) {
      calendarView = v;
      document.getElementById("view-btn-day").classList.toggle("active", v === "day");
      document.getElementById("view-btn-week").classList.toggle("active", v === "week");
      document.getElementById("view-btn-month").classList.toggle("active", v === "month");
      renderCalendar();
    }

    function navigatePeriod(delta) {
      if (calendarView === "day" || calendarView === "week") {
        // En mode Jour comme en mode Semaine, les flèches < et > permettent de changer de semaine (+7j / -7j) en se calant sur le lundi de la semaine
        const curMon = getMondayOf(selectedDate);
        selectedDate = new Date(curMon.getFullYear(), curMon.getMonth(), curMon.getDate() + delta * 7, 12, 0, 0);
        renderCalendar({ scrollStrip: true, alignMonday: true });
      } else {
        selectedDate = new Date(selectedDate.getFullYear(), selectedDate.getMonth() + delta, 1, 12, 0, 0);
        renderCalendar();
      }
    }

    function goToday() {
      const now = new Date();
      selectedDate = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 12, 0, 0);
      switchTab("agenda");
      calendarView = "day";
      document.getElementById("view-btn-day").classList.add("active");
      document.getElementById("view-btn-week").classList.remove("active");
      document.getElementById("view-btn-month").classList.remove("active");
      renderCalendar({ scrollStrip: true, alignMonday: true });
    }

    function getMondayOf(d) {
      const dt = new Date(d.getFullYear(), d.getMonth(), d.getDate(), 12, 0, 0);
      const day = dt.getDay();
      const diff = day === 0 ? -6 : 1 - day;
      dt.setDate(dt.getDate() + diff);
      return dt;
    }

    const MARIE_GARDES_STATIC = {
      "2026-11-02": {
        shortChip: "02/11 (23h)",
        shortHours: "23h",
        shortTag: "Marie 23h",
        bannerText: "Demi-garde jusqu'à 23h"
      },
      "2026-11-07": {
        shortChip: "07/11 (9-21h)",
        shortHours: "9h–21h",
        shortTag: "Marie 9-21h",
        bannerText: "Urgences 9h–21h"
      },
      "2026-11-17": {
        shortChip: "17/11 (24h)",
        shortHours: "24h",
        shortTag: "Marie 24h",
        bannerText: "Garde 24h"
      },
      "2026-11-21": {
        shortChip: "21/11 (7h30)",
        shortHours: "7h30",
        shortTag: "Marie 7h30",
        bannerText: "Formation dès 7h30"
      },
      "2026-12-17": {
        shortChip: "17/12 (24h)",
        shortHours: "24h",
        shortTag: "Marie 24h",
        bannerText: "Garde 24h"
      }
    };

    function getAllMarieGardesMap() {
      const map = Object.assign({}, MARIE_GARDES_STATIC);
      for (const rdv of (PERSONAL_MAIL_RDVS || [])) {
        if (!rdv || !rdv.isoDate || map[rdv.isoDate]) continue;
        const txt = `${rdv.title || ""} ${rdv.patient || ""} ${rdv.remarques || ""}`;
        if (/marie\s*(parizot)?.*garde|garde.*marie\s*(parizot)?/i.test(txt)) {
          const [y, m, d] = rdv.isoDate.split("-").map(Number);
          const dt = new Date(y, m - 1, d, 12, 0, 0);
          const lbl = dt.toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit" });
          map[rdv.isoDate] = {
            shortChip: `${lbl} (${rdv.horaire || "Garde"})`,
            shortHours: rdv.horaire || "Garde",
            shortTag: "Marie",
            bannerText: rdv.title || rdv.patient || "Garde Marie"
          };
        }
      }
      return map;
    }

    function getMarieGardeForIso(isoDate) {
      if (!isoDate) return null;
      const map = getAllMarieGardesMap();
      return map[isoDate] || null;
    }

    function renderMyGardesStrip() {
      const stripEl = document.getElementById("my-gardes-strip");
      if (!stripEl) return;
      const gMap = (appData && appData.gardes) ? appData.gardes : DEFAULT_GARDES_HIVER;
      const myDates = Object.keys(gMap).filter(k => gMap[k] && gMap[k].is_tl).sort();
      const selIso = dateToIso(selectedDate);

      const marieMap = getAllMarieGardesMap();
      const marieDates = Object.keys(marieMap).sort();
      const marieChips = marieDates.map(iso => {
        const mg = marieMap[iso];
        return `<button class="garde-chip-marie ${iso === selIso ? "active" : ""}" onclick="selectDayFromCalendar('${iso}')">${mg.shortChip}</button>`;
      }).join("");

      const chips = myDates.map(iso => {
        const [y, m, d] = iso.split("-").map(Number);
        const dt = new Date(y, m - 1, d, 12, 0, 0);
        const lbl = dt.toLocaleDateString("fr-FR", { weekday: "short", day: "2-digit", month: "short" });
        return `<button class="garde-chip ${iso === selIso ? "active" : ""}" onclick="selectDayFromCalendar('${iso}')">${lbl}</button>`;
      }).join("");

      stripEl.innerHTML = `<span class="garde-strip-lbl-marie">Marie</span>${marieChips}<a class="garde-strip-lbl" href="https://docs.google.com/spreadsheets/d/1_XCqFLamiYM02RamAfc1khawt-jU3RG0CUU20x_M_Lw/edit" target="_blank" rel="noopener">Gardes TL ↗</a>${chips}`;
    }

    function renderGardeBannerHtml(iso) {
      let out = "";
      const mg = getMarieGardeForIso(iso);
      if (mg) {
        out += `
          <div class="garde-banner is-marie">
            <span><strong>Garde Marie</strong> · ${mg.bannerText}</span>
            <span class="pill pill-marie">${mg.shortHours}</span>
          </div>
        `;
      }
      const g = getGardeForIso(iso);
      if (!g || !g.noms || g.noms.length === 0) return out;
      if (g.is_tl) {
        out += `
          <div class="garde-banner is-me">
            <span><strong>DE GARDE</strong> (${g.nature})</span>
            <span class="pill pill-danger">TL</span>
          </div>
        `;
        return out;
      }
      if (agendaScope === "mine") return out;
      out += `
        <div class="garde-banner">
          <span>Garde (${g.nature}) : <strong>Dr ${g.noms.join(" / ")}</strong></span>
          <span class="pill pill-cs">Garde</span>
        </div>
      `;
      return out;
    }

    function getShortVacTagForDay(iso, dt) {
      const dow = dt.getDay();
      const mg = getMarieGardeForIso(iso);
      const g = getGardeForIso(iso);
      if (dow === 0 || dow === 6) {
        if (g && g.is_tl) return { lbl: "🚨 TL", cls: "post-liberal" };
        if (mg) return { lbl: mg.shortTag, cls: "post-marie" };
        if (MY_VACATIONS[iso]) {
          const fp = (MY_VACATIONS[iso].am[0] || "").toLowerCase();
          if (fp.includes("j.a.e") || fp.includes("sims")) return { lbl: "JAE Écho", cls: "post-staff" };
          if (fp.includes("formation") || fp.includes("masterclass") || fp.includes("séminaire")) return { lbl: "Forma.", cls: "post-staff" };
        }
        if (agendaScope === "all" && g && g.noms && g.noms.length) {
          const shortG = g.noms[0].replace(/^Dr\s+/i, "").split(" ")[0];
          return { lbl: shortG, cls: "post-cs" };
        }
        return { lbl: "WE", cls: "post-libre" };
      }
      if (mg) return { lbl: mg.shortTag, cls: "post-marie" };
      if (g && g.is_tl) return { lbl: "Garde", cls: "post-liberal" };
      const myV = getMyVacationForIso(iso);
      const firstPost = (myV.am[0] || "").toLowerCase();
      if (firstPost.includes("pitié") || firstPost.includes("pitie")) return { lbl: "Pitié", cls: "post-libre" };
      if (firstPost.includes("férié")) return { lbl: "Férié", cls: "post-libre" };
      if (firstPost.includes("libéral") || firstPost.includes("jdp")) return { lbl: "JDP/GSH", cls: "post-liberal" };
      if (firstPost.includes("masterclass") || firstPost.includes("formation") || firstPost.includes("j.a.e")) return { lbl: "Master.", cls: "post-staff" };
      if (firstPost.includes("libre")) return { lbl: "Libre", cls: "post-libre" };
      if (myV.isConge || /cong[ée]|vacances/.test(firstPost)) return { lbl: "Congés", cls: "post-libre" };
      if (myV.offCochin) return { lbl: "Hors Cochin", cls: "post-libre" };
      const def = MAQUETTE_DEFAULT_DOW[dow] || { short: "Cochin", color: "post-cs" };
      return { lbl: def.short, cls: def.color };
    }

    function renderWeekStripBar(allEvents, opts) {
      const stripContainer = document.getElementById("week-strip-container");
      if (!stripContainer) return;
      if (calendarView === "month") {
        stripContainer.innerHTML = "";
        return;
      }

      const activeMon = getMondayOf(selectedDate);
      const activeMonIso = dateToIso(activeMon);

      // En mode SEMAINE : afficher les cases résumées de chaque semaine (défilables et cliquables)
      if (calendarView === "week") {
        const existingWeekScroll = document.getElementById("weeks-selector-scroll");
        const prevWeekScrollLeft = existingWeekScroll ? existingWeekScroll.scrollLeft : null;

        const startMon = new Date(2026, 9, 26, 12, 0, 0);
        const weeksList = [];
        for (let w = 0; w < 18; w++) {
          const m = new Date(startMon.getFullYear(), startMon.getMonth(), startMon.getDate() + w * 7, 12, 0, 0);
          weeksList.push(m);
        }
        if (!weeksList.some(m => dateToIso(m) === activeMonIso)) {
          weeksList.push(activeMon);
          weeksList.sort((a, b) => a.getTime() - b.getTime());
        }

        let cardsHtml = "";
        for (const mon of weeksList) {
          const monIso = dateToIso(mon);
          const sun = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 6, 12, 0, 0);
          const mLbl = mon.toLocaleDateString("fr-FR", { day: "2-digit", month: "short" }).replace(".", "");
          const sLbl = sun.toLocaleDateString("fr-FR", { day: "2-digit", month: "short" }).replace(".", "");

          let nbGestes = 0;
          let nbCs = 0;
          let nbPersoRdv = 0;
          let hasGarde = false;
          let nbMarieGardes = 0;
          let hasLiberal = false;
          let hasMaster = false;

          for (let d = 0; d < 7; d++) {
            const cur = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + d, 12, 0, 0);
            const iso = dateToIso(cur);
            const g = getGardeForIso(iso);
            if (g && g.is_tl) hasGarde = true;
            if (getMarieGardeForIso(iso)) nbMarieGardes++;
            const myV = getMyVacationForIso(iso);
            const vTxt = [...myV.am, ...myV.pm].join(" ").toLowerCase();
            if (vTxt.includes("libéral") || vTxt.includes("jdp") || vTxt.includes("geoffroy")) hasLiberal = true;
            if (vTxt.includes("masterclass") || vTxt.includes("formation") || vTxt.includes("j.a.e")) hasMaster = true;

            const dEvs = allEvents.filter(e => e.isoDate === iso);
            for (const ev of dEvs) {
              if (ev.category === "acte" || ev.category === "biopsie") nbGestes++;
              else if (ev.category === "cs" || ev.category === "img") nbCs++;
              else if (ev.category === "mail-rdv") nbPersoRdv++;
            }
          }

          const totalRdv = nbGestes + nbCs + nbPersoRdv;
          let badges = "";
          if (nbMarieGardes > 0) badges += `<span class="wsc-tag pill-marie">Marie (${nbMarieGardes})</span>`;
          if (nbGestes > 0) badges += `<span class="wsc-tag pill-acte">${nbGestes} Geste${nbGestes > 1 ? "s" : ""}</span>`;
          if (nbCs > 0) badges += `<span class="wsc-tag pill-cs">${nbCs} CS/Exam</span>`;
          if (hasGarde) badges += `<span class="wsc-tag pill-danger">Garde TL</span>`;
          if (hasLiberal) badges += `<span class="wsc-tag post-liberal">JDP/GSH</span>`;
          if (hasMaster) badges += `<span class="wsc-tag post-staff">Forma.</span>`;
          if (!badges) badges = `<span class="wsc-tag post-libre">Planning std</span>`;

          const isActive = (monIso === activeMonIso);
          cardsHtml += `
            <div class="week-sel-card ${isActive ? "active" : ""} ${hasGarde ? "has-garde" : ""}" id="wsc-${monIso}" onclick="selectWeekFromSummary('${monIso}')">
              <div class="wsc-title">
                <span>${mLbl} – ${sLbl}</span>
                <span style="font-size:9.5px; color:var(--primary);">${totalRdv > 0 ? totalRdv + " RDV" : ""}</span>
              </div>
              <div class="wsc-badges">${badges}</div>
            </div>
          `;
        }
        stripContainer.innerHTML = `<div class="weeks-selector-row" id="weeks-selector-scroll">${cardsHtml}</div>`;
        const newWeekScroll = document.getElementById("weeks-selector-scroll");
        if (newWeekScroll) {
          if (prevWeekScrollLeft !== null && !(opts && opts.scrollStrip)) {
            newWeekScroll.scrollLeft = prevWeekScrollLeft;
          } else {
            const activeEl = document.getElementById("wsc-" + activeMonIso);
            if (activeEl) {
              newWeekScroll.scrollLeft = Math.max(0, activeEl.offsetLeft - (newWeekScroll.clientWidth - activeEl.offsetWidth) / 2);
            }
          }
        }
        return;
      }

      // En mode JOUR : Barre des jours défilable horizontalement (Lundi -> Vendredi en grand + Samedi/Dimanche en petit)
      const existingDayScroll = document.getElementById("day-strip-scroll");
      const prevDayScrollLeft = existingDayScroll ? existingDayScroll.scrollLeft : null;

      const selIso = dateToIso(selectedDate);
      const startDay = new Date(2026, 9, 26, 12, 0, 0);
      const endDay = new Date(2027, 1, 7, 12, 0, 0);
      const minDate = selectedDate < startDay ? new Date(selectedDate.getFullYear(), selectedDate.getMonth(), selectedDate.getDate() - 7, 12, 0, 0) : startDay;
      const maxDate = selectedDate > endDay ? new Date(selectedDate.getFullYear(), selectedDate.getMonth(), selectedDate.getDate() + 14, 12, 0, 0) : endDay;

      let cellsHtml = "";
      const cur = new Date(minDate.getTime());
      while (cur <= maxDate) {
        const iso = dateToIso(cur);
        const g = getGardeForIso(iso);
        const mg = getMarieGardeForIso(iso);
        const evCnt = allEvents.filter(e => e.isoDate === iso).length;
        const tag = getShortVacTagForDay(iso, cur);
        const dowNum = cur.getDay();
        const isWe = (dowNum === 0 || dowNum === 6);
        const dowLbl = cur.toLocaleDateString("fr-FR", { weekday: "short" }).replace(".", "");
        const dayNum = cur.getDate();
        const monthShort = cur.toLocaleDateString("fr-FR", { month: "short" }).replace(".", "");
        const monthFull = cur.toLocaleDateString("fr-FR", { month: "long", year: "numeric" });

        if (isWe) {
          const weSub = (mg && g && g.is_tl)
            ? "Marie+TL"
            : (mg ? mg.shortHours : (evCnt > 0 ? `${evCnt} RDV` : (agendaScope === "all" && g && g.noms && g.noms.length > 1 ? g.noms[1].split(" ")[0] : "")));
          const weTitle = (agendaScope === "all" && g && g.noms)
            ? `Garde ${dowLbl} ${dayNum} : ${g.noms.join(" / ")}`
            : (g && g.is_tl ? `Garde TL ${dowLbl} ${dayNum}` : (mg ? `Garde Marie (${mg.shortHours})` : `${dowLbl} ${dayNum}`));
          cellsHtml += `
            <div class="ws-day is-weekend ${iso === selIso ? "active" : ""} ${g && g.is_tl ? "is-garde" : ""} ${mg ? "is-marie-garde" : ""}" id="ws-day-${iso}" data-month="${monthFull}" onclick="selectDayFromWeekStrip('${iso}')" title="${weTitle}">
              <span class="ws-dow">${dowLbl}</span>
              <span class="ws-num">${dayNum}</span>
              <span class="ws-vac ${tag.cls}">${tag.lbl}</span>
              ${weSub ? `<span class="ws-cnt">${weSub}</span>` : ""}
            </div>
          `;
        } else {
          cellsHtml += `
            <div class="ws-day ${iso === selIso ? "active" : ""} ${g && g.is_tl ? "is-garde" : ""} ${mg ? "is-marie-garde" : ""}" id="ws-day-${iso}" data-month="${monthFull}" onclick="selectDayFromWeekStrip('${iso}')">
              <span class="ws-dow">${dowLbl}</span>
              <span class="ws-num">${dayNum}<span class="ws-mon">${monthShort}</span></span>
              <span class="ws-vac ${tag.cls}">${tag.lbl}</span>
              ${(dowNum === 1 && !RCP_META_OS_NO_SESSION.has(iso) && (getMyVacationForIso(iso).am || []).some(isRcpMetaOsPoste))
                ? `<a class="ws-teams" href="${RCP_META_OS_TEAMS_URL}" target="_blank" rel="noopener" onclick="event.stopPropagation();" title="Rejoindre la RCP Méta-Os sur Teams">📹 Teams</a>`
                : `<span class="ws-cnt">${evCnt > 0 ? evCnt + " RDV" : "·"}</span>`}
            </div>
          `;
        }
        cur.setDate(cur.getDate() + 1);
      }
      const initialMonthFull = selectedDate.toLocaleDateString("fr-FR", { month: "long", year: "numeric" });
      stripContainer.innerHTML = `
        <div class="day-strip-month-header">
          <span id="day-strip-visible-month">📅 ${initialMonthFull}</span>
        </div>
        <div class="day-strip-scroll" id="day-strip-scroll" onscroll="updateDayStripVisibleMonth()">${cellsHtml}</div>
      `;
      const newDayScroll = document.getElementById("day-strip-scroll");
      if (newDayScroll) {
        if (prevDayScrollLeft !== null && !(opts && opts.scrollStrip)) {
          newDayScroll.scrollLeft = prevDayScrollLeft;
        } else {
          const targetIso = (opts && opts.alignMonday) ? activeMonIso : getMondayOf(selectedDate) ? dateToIso(getMondayOf(selectedDate)) : selIso;
          const monEl = document.getElementById("ws-day-" + targetIso) || document.getElementById("ws-day-" + selIso);
          if (monEl) {
            newDayScroll.scrollLeft = Math.max(0, monEl.offsetLeft);
          }
        }
        updateDayStripVisibleMonth();
      }
    }

    function updateDayStripVisibleMonth() {
      const sc = document.getElementById("day-strip-scroll");
      const lbl = document.getElementById("day-strip-visible-month");
      if (!sc || !lbl) return;
      const leftEdge = sc.scrollLeft + 10;
      const rightEdge = sc.scrollLeft + sc.clientWidth - 10;
      const days = sc.querySelectorAll(".ws-day");
      let firstM = "";
      let lastM = "";
      for (const d of days) {
        const dLeft = d.offsetLeft;
        const dRight = dLeft + d.offsetWidth;
        if (dRight >= leftEdge && dLeft <= rightEdge) {
          const m = d.getAttribute("data-month") || "";
          if (!firstM) firstM = m;
          lastM = m;
        }
      }
      if (firstM && lastM) {
        lbl.textContent = firstM === lastM ? `📅 ${firstM}` : `📅 ${firstM} – ${lastM}`;
      }
    }

    function selectWeekFromSummary(monIso) {
      const [y, m, d] = monIso.split("-").map(Number);
      selectedDate = new Date(y, m - 1, d, 12, 0, 0);
      renderCalendar({ scrollStrip: false });
    }

    function selectDayFromWeekStrip(iso) {
      const [y, m, d] = iso.split("-").map(Number);
      selectedDate = new Date(y, m - 1, d, 12, 0, 0);
      renderCalendar({ scrollStrip: false });
    }

    function renderCalendar(opts) {
      renderMyGardesStrip();
      renderPatientNotesPanel();
      const container = document.getElementById("calendar-container");
      const titleEl = document.getElementById("period-title");
      const subEl = document.getElementById("period-sub");
      const allEvents = filterEventsByScope(getAllTimedEvents());
      const isGeneral = (agendaScope === "all");

      renderWeekStripBar(allEvents, opts);

      if (calendarView === "day") {
        const iso = dateToIso(selectedDate);
        titleEl.textContent = selectedDate.toLocaleDateString("fr-FR", {
          weekday: "long",
          day: "numeric",
          month: "long",
          year: "numeric"
        });
        const myVac = getMyVacationForIso(iso);
        if (myVac.note) {
          subEl.textContent = myVac.note;
          subEl.style.display = "block";
        } else {
          subEl.textContent = "";
          subEl.style.display = "none";
        }

        const genVac = getGeneralPlanningForIso(iso);
        const dayEvents = allEvents.filter(e => e.isoDate === iso);
        const isWeekendDay = (selectedDate.getDay() === 0 || selectedDate.getDay() === 6);
        const gDay = getGardeForIso(iso);

        let weekendCardHtml = "";
        if (isWeekendDay) {
          if (gDay && gDay.is_tl) {
            weekendCardHtml = `
              <div class="vac-card vac-card-we">
                <div class="vac-period">🚨 Week-end — De garde Imagerie Cochin</div>
                <div class="vac-card-we-body">
                  Garde Imagerie Cochin : Dr ${gDay.noms.join(" / ")}
                </div>
              </div>
            `;
          } else if (!isGeneral && MY_VACATIONS[iso]) {
            weekendCardHtml = `
              <div class="vac-card">
                <div class="vac-period">Week-end (TL)</div>
                <div class="post-pills">${renderPostPills(MY_VACATIONS[iso].am, false, "am")}</div>
              </div>
            `;
          } else if (isGeneral) {
            weekendCardHtml = `
              <div class="vac-card">
                <div class="vac-period">Week-end — Permanence des soins & Gardes</div>
                <div class="post-pills"><span class="post-pill post-cs">Garde : Dr ${(gDay && gDay.noms && gDay.noms.length) ? gDay.noms.join(" / ") : "Non renseigné"}</span></div>
              </div>
            `;
          } else {
            weekendCardHtml = `
              <div class="vac-card">
                <div class="vac-period">Week-end (TL)</div>
                <div class="post-pills"><span class="post-pill post-libre">Repos (hors garde Cochin)</span></div>
              </div>
            `;
          }
        }

        let html = `
          ${renderGardeBannerHtml(iso)}
          ${!isWeekendDay ? `
            <div class="vac-grid">
              <div class="vac-card">
                <div class="vac-period">${isGeneral ? "Matin (Chefs Radio B)" : "Matin (TL)"}</div>
                <div class="post-pills">${renderPostPills(isGeneral ? genVac.am : myVac.am, isGeneral, "am", true, iso)}</div>
              </div>
              <div class="vac-card">
                <div class="vac-period">${isGeneral ? "Après-midi (Chefs Radio B)" : "Après-midi (TL)"}</div>
                <div class="post-pills">${renderPostPills(isGeneral ? genVac.pm : myVac.pm, isGeneral, "pm", true, iso)}</div>
              </div>
            </div>
          ` : weekendCardHtml}
          <div class="section-label">
            <span>${isGeneral ? "Patients du service" : "Patients & RDV"} (${dayEvents.length})</span>
          </div>
        `;

        html += dayEvents.length === 0
          ? `<div class="empty-state">${myVac.offCochin && !isGeneral ? "Journée hors Cochin." : "Aucun RDV programmé sur ce créneau."}</div>`
          : dayEvents.map(ev => renderEventCard(ev, false)).join("");

        html += renderMorningSecMailCardHtml(iso, dayEvents);

        container.innerHTML = html;

      } else if (calendarView === "week") {
        const mon = getMondayOf(selectedDate);
        const fri = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 4, 12, 0, 0);
        const sat = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 5, 12, 0, 0);
        const sun = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 6, 12, 0, 0);
        titleEl.textContent = `Semaine du ${mon.getDate()}/${mon.getMonth() + 1} au ${fri.getDate()}/${fri.getMonth() + 1} (+ WE ${sat.getDate()}-${sun.getDate()}/${sun.getMonth() + 1})`;
        subEl.textContent = "";
        subEl.style.display = "none";

        // 1. Vue synthétique mobile Lundi -> Vendredi (5 colonnes côte à côte) + Samedi/Dimanche en petit
        let fiveColsHtml = "";
        for (let i = 0; i < 5; i++) {
          const cur = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + i, 12, 0, 0);
          const iso = dateToIso(cur);
          const g = getGardeForIso(iso);
          const mg = getMarieGardeForIso(iso);
          const tag = getShortVacTagForDay(iso, cur);
          const dayEvs = allEvents.filter(e => e.isoDate === iso);
          const dowShort = cur.toLocaleDateString("fr-FR", { weekday: "short" }).replace(".", "");
          const showWeekColGarde = (g && g.is_tl) || (isGeneral && g && g.noms && g.noms.length);
          fiveColsHtml += `
            <div class="v3-week-5col-cell ${g && g.is_tl ? "is-garde" : ""}" onclick="selectDayFromCalendar('${iso}')">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-size:9px;font-weight:800;text-transform:uppercase;color:var(--text-muted);">${dowShort}</span>
                <span style="font-size:11px;font-weight:800;color:var(--text);">${cur.getDate()}</span>
              </div>
              <span class="ws-vac ${tag.cls}" style="width:100%;text-align:center;font-size:8px;padding:2px 2px;">${tag.lbl}</span>
              ${showWeekColGarde ? `<div class="we-pill-doc" style="font-size:7.5px;">${g.is_tl ? "🚨 Garde TL" : g.noms[0]}</div>` : ""}
              <div style="font-size:8px;color:var(--text-muted);text-align:center;">${dayEvs.length > 0 ? `${dayEvs.length} RDV` : "·"}</div>
            </div>
          `;
        }

        const satIso = dateToIso(sat);
        const sunIso = dateToIso(sun);
        const gSat = getGardeForIso(satIso);
        const gSun = getGardeForIso(sunIso);
        const mgSat = getMarieGardeForIso(satIso);
        const mgSun = getMarieGardeForIso(sunIso);

        const formatWePillText = (gWe, mgWe, weIso) => {
          const parts = [];
          if (gWe && gWe.is_tl) parts.push("🚨 Garde TL");
          else if (isGeneral && gWe && gWe.noms && gWe.noms.length) parts.push(`Garde : Dr ${gWe.noms.join("/")}`);
          if (mgWe) parts.push(`Marie (${mgWe.shortHours})`);
          if (MY_VACATIONS[weIso]) {
            const fp = (MY_VACATIONS[weIso].am[0] || "");
            parts.push(fp.replace(/^Formation\s*:\s*/i, ""));
          }
          const weEvs = allEvents.filter(e => e.isoDate === weIso && e.category !== "marie-garde");
          if (weEvs.length > 0 && !MY_VACATIONS[weIso]) {
            parts.push(`${weEvs.length} RDV`);
          }
          return parts.length > 0 ? parts.join(" • ") : "Repos";
        };
        const satPillCls = (gSat && gSat.is_tl) ? "is-garde" : (mgSat ? "is-marie-garde" : "");
        const sunPillCls = (gSun && gSun.is_tl) ? "is-garde" : (mgSun ? "is-marie-garde" : "");

        let html = `
          <div class="v3-week-5col-grid">${fiveColsHtml}</div>
          <div class="v3-weekend-gardes-bar">
            <div class="v3-weekend-garde-pill ${satPillCls}" onclick="selectDayFromCalendar('${satIso}')">
              <span class="we-pill-day">SAM. ${sat.getDate()}/${sat.getMonth() + 1}</span>
              <span class="we-pill-doc">${formatWePillText(gSat, mgSat, satIso)}</span>
            </div>
            <div class="v3-weekend-garde-pill ${sunPillCls}" onclick="selectDayFromCalendar('${sunIso}')">
              <span class="we-pill-day">DIM. ${sun.getDate()}/${sun.getMonth() + 1}</span>
              <span class="we-pill-doc">${formatWePillText(gSun, mgSun, sunIso)}</span>
            </div>
          </div>
        `;

        // 2. Cartes détaillées du Lundi au Vendredi (+ Samedi/Dimanche s'il y a un événement ou une formation)
        for (let i = 0; i < 7; i++) {
          const cur = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + i, 12, 0, 0);
          const iso = dateToIso(cur);
          const myVac = getMyVacationForIso(iso);
          const genVac = getGeneralPlanningForIso(iso);
          const g = getGardeForIso(iso);
          const mg = getMarieGardeForIso(iso);
          const dayEvs = allEvents.filter(e => e.isoDate === iso);
          if (i >= 5 && dayEvs.length === 0 && !MY_VACATIONS[iso] && !(g && g.is_tl) && !mg) continue;
          const dayName = cur.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "short" });

          let gardeBadge = `<span class="pill pill-cs">${dayEvs.length} RDV</span>`;
          if (mg && g && g.is_tl) {
            gardeBadge = `<span class="pill pill-marie">Marie (${mg.shortHours})</span> <span class="pill pill-danger">DE GARDE TL</span>`;
          } else if (mg) {
            gardeBadge = `<span class="pill pill-marie">Marie (${mg.shortHours})</span>`;
          } else if (g && g.is_tl) {
            gardeBadge = `<span class="pill pill-danger">DE GARDE</span>`;
          } else if (isGeneral && g && g.noms && g.noms.length) {
            gardeBadge = `<span class="pill pill-cs">Garde : ${g.noms.join("/")}</span>`;
          }

          const cardStyle = (g && g.is_tl)
            ? "border-color:#EF4444;background:rgba(239,68,68,0.08);"
            : (mg ? "border-left:3px solid #EC4899;" : "");

          html += `
            <div class="week-day-card" style="${cardStyle}">
              <div class="week-day-header" onclick="selectDayFromCalendar('${iso}')">
                <span class="week-day-name">${dayName}</span>
                <div style="display:flex;gap:4px;align-items:center;">${gardeBadge}</div>
              </div>
              <div style="display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:6px; margin-bottom:6px;">
                <div><div style="font-size:9px;font-weight:700;color:var(--text-muted);text-transform:uppercase;margin-bottom:3px;">Matin</div>${renderPostPills(isGeneral ? genVac.am : myVac.am, isGeneral, "am", false, iso)}</div>
                <div><div style="font-size:9px;font-weight:700;color:var(--text-muted);text-transform:uppercase;margin-bottom:3px;">Après-midi</div>${renderPostPills(isGeneral ? genVac.pm : myVac.pm, isGeneral, "pm", false, iso)}</div>
              </div>
              ${dayEvs.map(ev => renderEventCard(ev, false)).join("")}
              ${renderMorningSecMailCardHtml(iso, dayEvs)}
            </div>
          `;
        }
        container.innerHTML = html;

      } else {
        const year = selectedDate.getFullYear();
        const month = selectedDate.getMonth();
        titleEl.textContent = new Date(year, month, 1).toLocaleDateString("fr-FR", { month: "long", year: "numeric" });
        subEl.textContent = "";
        subEl.style.display = "none";

        const firstDay = new Date(year, month, 1, 12, 0, 0);
        const startOffset = (firstDay.getDay() + 6) % 7;
        const gridStart = new Date(year, month, 1 - startOffset, 12, 0, 0);

        let html = `
          <div class="month-grid-header">
            <div>Lun</div><div>Mar</div><div>Mer</div><div>Jeu</div><div>Ven</div><div>Sam</div><div>Dim</div>
          </div>
          <div class="month-grid">
        `;

        const selectedIso = dateToIso(selectedDate);

        for (let i = 0; i < 42; i++) {
          const cellDate = new Date(gridStart.getFullYear(), gridStart.getMonth(), gridStart.getDate() + i, 12, 0, 0);
          const iso = dateToIso(cellDate);
          const isOtherMonth = cellDate.getMonth() !== month;
          const evs = allEvents.filter(e => e.isoDate === iso);
          const g = getGardeForIso(iso);
          const mg = getMarieGardeForIso(iso);
          const dow = cellDate.getDay();

          let tagHtml = "";
          let deskVacsHtml = "";
          if (g && g.is_tl) {
            tagHtml = `<div class="month-vac-tag" style="background:rgba(220,38,38,0.35);color:#FCA5A5;">GARDE</div>`;
          } else if (mg) {
            tagHtml = `<div class="month-vac-tag post-marie">${mg.shortTag}</div>`;
          } else if (MY_VACATIONS[iso] && (dow === 0 || dow === 6)) {
            const fp = (MY_VACATIONS[iso].am[0] || "").toLowerCase();
            const shortWeLbl = (fp.includes("j.a.e") || fp.includes("sims")) ? "JAE Écho" : "Forma.";
            tagHtml = `<div class="month-vac-tag post-staff">${shortWeLbl}</div>`;
          } else if (isGeneral && g && g.noms && g.noms.length && (dow === 0 || dow === 6)) {
            tagHtml = `<div class="month-vac-tag" style="background:rgba(59,130,246,0.2);color:#93C5FD;">${g.noms[0].slice(0, 6)}</div>`;
          } else if (dow >= 1 && dow <= 5 && cellDate >= new Date(2026, 10, 2)) {
            const myV = getMyVacationForIso(iso);
            const firstPost = (myV.am[0] || "").toLowerCase();
            if (firstPost.includes("férié")) {
              tagHtml = `<div class="month-vac-tag post-libre">Férié</div>`;
            } else if (firstPost.includes("libéral") || firstPost.includes("jdp")) {
              tagHtml = `<div class="month-vac-tag post-liberal">JDP/GSH</div>`;
            } else if (firstPost.includes("masterclass")) {
              tagHtml = `<div class="month-vac-tag post-staff">OsteoCool</div>`;
            } else if (myV.isConge || /cong[ée]|vacances/.test(firstPost)) {
              tagHtml = `<div class="month-vac-tag post-libre">Congés</div>`;
            } else if (myV.offCochin) {
              tagHtml = `<div class="month-vac-tag post-libre">${firstPost.includes("libre") ? "Libre" : "Hors Cochin"}</div>`;
            } else {
              const def = MAQUETTE_DEFAULT_DOW[dow];
              tagHtml = `<div class="month-vac-tag ${def.color}">${def.short}</div>`;
            }
          }

          if ((dow >= 1 && dow <= 5 && cellDate >= new Date(2026, 9, 26)) || MY_VACATIONS[iso]) {
            const myV = getMyVacationForIso(iso);
            const amStr = (myV.am || []).join(" / ").replace(/\s*\(.*?\)/g, "");
            const pmStr = (myV.pm || []).join(" / ").replace(/\s*\(.*?\)/g, "");
            const amCls = postColorClass(myV.am[0] || "");
            const pmCls = postColorClass(myV.pm[0] || "");
            const rcpLine = (myV.am || []).some(isRcpMetaOsPoste) ? rcpTeamsLinkHtml(iso, "month-desk-vac-line post-staff") : "";
            if (amStr === pmStr && amStr) {
              deskVacsHtml = `<div class="month-desk-vacs"><div class="month-desk-vac-line ${amCls}">${amStr}</div>${rcpLine}</div>`;
            } else {
              deskVacsHtml = `
                <div class="month-desk-vacs">
                  ${amStr ? `<div class="month-desk-vac-line ${amCls}">M : ${amStr}</div>` : ""}
                  ${pmStr ? `<div class="month-desk-vac-line ${pmCls}">AP : ${pmStr}</div>` : ""}
                  ${rcpLine}
                </div>
              `;
            }
          } else if (isGeneral && g && g.noms && g.noms.length) {
            deskVacsHtml = `<div class="month-desk-vacs"><div class="month-desk-vac-line post-sau">Garde : ${g.noms.join("/")}</div></div>`;
          }

          const deskCntHtml = (g && g.is_tl)
            ? `<span class="month-desk-cnt" style="background:rgba(239,68,68,0.28);color:#FCA5A5;">GARDE</span>`
            : (mg
                ? `<span class="month-desk-cnt" style="background:#DB2777;color:#FFF;">Marie</span>`
                : (evs.length > 0 ? `<span class="month-desk-cnt">${evs.length} RDV</span>` : ""));

          const deskEvsHtml = evs.length > 0
            ? `<div class="month-desk-evs">
                ${evs.slice(0, 3).map(e => {
                  const pLabel = (e.category === "mail-rdv" || e.category === "marie-garde") ? e.title : String(e.patient || "").replace(/^(Mme|M\.|Mr|Mlle)\s+/i, "");
                  const hShort = String(e.horaire || "").replace(":00", "h").replace("h00", "h");
                  return `<div class="month-desk-ev type-${e.category}"><strong>${hShort}</strong> ${pLabel}</div>`;
                }).join("")}
                ${evs.length > 3 ? `<div class="month-desk-more">+${evs.length - 3} autre${evs.length - 3 > 1 ? "s" : ""}</div>` : ""}
              </div>`
            : "";

          const dotsHtml = evs.slice(0, 6).map(e => `<span class="m-dot ${e.category}"></span>`).join("");

          html += `
            <div class="month-cell ${isOtherMonth ? "other-month" : ""} ${iso === selectedIso ? "selected" : ""} ${g && g.is_tl ? "is-tl-garde" : ""} ${mg ? "is-marie-garde" : ""}" onclick="selectDayFromMonth('${iso}')">
              <div class="month-cell-top">
                <div class="month-day-num">${cellDate.getDate()}</div>
                ${deskCntHtml}
              </div>
              ${tagHtml}
              ${deskVacsHtml}
              ${deskEvsHtml}
              <div class="month-dots">${dotsHtml}</div>
            </div>
          `;
        }
        html += `</div>`;

        const selEvs = allEvents.filter(e => e.isoDate === selectedIso);
        const selMyVac = getMyVacationForIso(selectedIso);
        const selGenVac = getGeneralPlanningForIso(selectedIso);
        const selTitle = selectedDate.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
        html += `
          <div class="section-label" style="margin-top:12px;">
            <span>${selTitle} (${selEvs.length} RDV)</span>
          </div>
          ${renderGardeBannerHtml(selectedIso)}
          <div class="vac-grid">
            <div class="vac-card"><div class="vac-period">Matin</div><div class="post-pills">${renderPostPills(isGeneral ? selGenVac.am : selMyVac.am, isGeneral, "am", true, selectedIso)}</div></div>
            <div class="vac-card"><div class="vac-period">Après-midi</div><div class="post-pills">${renderPostPills(isGeneral ? selGenVac.pm : selMyVac.pm, isGeneral, "pm", true, selectedIso)}</div></div>
          </div>
          ${selEvs.map(ev => renderEventCard(ev, false)).join("")}
          ${renderMorningSecMailCardHtml(selectedIso, selEvs)}
        `;
        container.innerHTML = html;
      }
    }

    function isTuesdayIso(isoDate) {
      const [y, m, d] = String(isoDate || "").split("-").map(Number);
      if (!y || !m || !d) return false;
      return new Date(y, m - 1, d, 12, 0, 0).getDay() === 2;
    }

    function getMorningConsultationsForIso(isoDate, dayEventsInput) {
      const list = Array.isArray(dayEventsInput)
        ? dayEventsInput
        : filterEventsByScope(getAllTimedEvents()).filter(e => e.isoDate === isoDate);
      const isTue = isTuesdayIso(isoDate);
      return list.filter(ev => {
        const med = String(ev.medecin || "").toLowerCase();
        if (med && !med.includes("lefevre") && !med.includes("lefèvre") && !/\\btl\\b/.test(med)) return false;
        if (isTue) {
          return ev.category === "cs" || ev.category === "acte" || ev.category === "biopsie";
        }
        if (ev.category !== "cs") return false;
        const hStr = String(ev.horaire || "").trim();
        const mH = hStr.match(/^(\\d{1,2})/);
        if (mH) {
          const hr = parseInt(mH[1], 10);
          if (hr >= 13) return false;
        }
        return true;
      });
    }

    function inferSecretaryActionForCs(ev) {
      const sEntry = getSuiviEntry(ev);
      const prof = inferPatientCrProfile(ev);
      const master = findPatientMasterRecord(ev.patient, ev.ipp) || {};
      const ippClean = resolvePatientIpp(ev.patient, ev.ipp, master, prof);
      const withIppSuffix = (txt) => {
        const s = String(txt || "").trim();
        if (!s || !ippClean || s.includes(ippClean)) return s;
        if (s.includes(" -> ")) return s.replace(" -> ", ` (IPP ${ippClean}) -> `);
        return `${s} (IPP ${ippClean})`;
      };
      const isActeEv = (ev.category === "acte" || ev.category === "biopsie");
      const hasPostOpSecAction = Boolean(prof.secAction && (prof.customCroBody || prof._croUpdated));
      const isStalePreopSecAction = Boolean(
        isActeEv && prof.secAction && !hasPostOpSecAction &&
        /(?:d[ée]j[àa]\s+programm[ée]|venir accompagn[ée]|apporter le bilan|bilan sanguin|arr[êe]t de l['’]aspirine|avant le geste|convocation|programmer une (?:cryo|radiofr|infiltration|cimento))/i.test(prof.secAction)
      );
      // Les CR dictés (Écoute intelligente) et renvois Sheet ne sont pas des consignes secrétariat : seules les notes saisies à la main comptent.
      const customNote = [
        stripSheetSuiviPlaceholders(String(sEntry.suivi_cs || "").split(/—\\s*CR de consultation dicté/)[0]),
        stripSheetSuiviPlaceholders(sEntry.remarques || "")
      ]
        .map(x => String(x || "").trim())
        .filter(Boolean)
        .join(" • ");
      if (isActeEv && hasPostOpSecAction) {
        return withIppSuffix(prof.secAction);
      }
      if (customNote) {
        return withIppSuffix(customNote);
      }
      if (prof.secAction && !isStalePreopSecAction) {
        return withIppSuffix(prof.secAction);
      }
      if (ev.category === "cs") {
        const dicteTxt = findDictatedConsultationCr(ev, "preop", sEntry) || findDictatedConsultationCr(ev, "suivi", sEntry);
        if (dicteTxt) {
          const paras = dicteTxt.split(/\\n\\s*\\n/).map(p => p.trim()).filter(p => p && !/^ch[eè]r/i.test(p) && !/^bien confraternellement/i.test(p));
          const decPara = paras.find(p => /(?:je retiens|indication|pas d['’]indication|programm[ée]|envisag[ée]|contr[ôo]le|scanner|irm|t[ée]l[ée]consultation|r[ée][ée]valuation|avis )/i.test(p)) || paras[paras.length - 1];
          if (decPara) {
            return withIppSuffix(decPara.replace(/\\s+/g, " ").trim());
          }
        }
      }
      if (ev.category === "acte" || ev.category === "biopsie") {
        const gType = detectCroGestureType(ev, prof, sEntry);
        const isOnco = isOncologicContext(ev, prof, sEntry);
        const acteLbl = String(ev.title || prof.gesteRealise || "Geste interventionnel").trim();
        const hasBiop = /biopsie|tr[ée]phine|anapath|pr[ée]l[èe]vement/i.test(`${ev.title || ""} ${ev.remarques || ""} ${prof.gesteRealise || ""} ${prof.detailsProcedure || ""} ${(sEntry && sEntry.materiel) || ""}`);
        if ((ev.category === "biopsie" || gType === "biopsie") && !/cryo|radiofr[ée]quence|\brf\b|cimento|alcoolisation|ost[ée]ocool|\bect\b/i.test(acteLbl)) {
          return withIppSuffix(`${acteLbl} réalisé(e) -> programmer une téléconsultation de suivi à un peu plus d'un mois pour résultats anatomopathologiques.`);
        }
        if (isOnco || gType === "ect" || gType === "osteocool") {
          const imgType = (gType === "ect" || gType === "osteocool" || gType === "cryo_desmoide") ? "IRM de contrôle" : "imagerie de contrôle";
          return withIppSuffix(`${acteLbl} réalisé(e) -> programmer une téléconsultation de suivi à un peu plus d'un mois avec ${imgType}${hasBiop ? " et résultats anatomopathologiques" : ""}.`);
        }
        return withIppSuffix(`${acteLbl} réalisé(e) -> programmer une téléconsultation de suivi à un peu plus d'un mois, sans imagerie de contrôle${hasBiop ? " (avec résultats anatomopathologiques)" : ""}.`);
      }
      const mRem = String(master["Instructions & Remarques Cliniques"] || "");
      const mEch = String(master["Échéance / Rendez-vous"] || "");
      const mInterv = String(master["Type d'Intervention / Suivi"] || "");
      const arrowMatch = (mRem + " " + String(ev.remarques || "")).match(/->\\s*([^\\n]+)/);
      if (arrowMatch) {
        return withIppSuffix(arrowMatch[1].trim());
      }
      if (prof.gesteRetenu && !prof.gesteRetenu.includes("À préciser") && !prof.gesteRetenu.includes("[<")) {
        return withIppSuffix(`À programmer : ${prof.gesteRetenu}${mEch && !/^CS\\s/i.test(mEch) ? ` (${mEch})` : ""}.`);
      }
      if (mInterv && mInterv !== "-") {
        return withIppSuffix(`${mInterv}${mEch ? ` (${mEch})` : ""}.`);
      }
      return withIppSuffix(String(ev.remarques || ev.title || "Suite à programmer selon CR de consultation / opératoire."));
    }

    // Format simple voulu par Thomas : « Salut les filles, Pouvez vous programmer : … merci ++ »
    function simplifySecActionForMail(actionStr) {
      let txt = String(actionStr || "").replace(/\\s*\\(IPP\\s*\\d+\\)/g, "").replace(/\\s+/g, " ").trim();
      let geste = "";
      const arrowIdx = txt.indexOf(" -> ");
      if (arrowIdx >= 0) {
        geste = txt.slice(0, arrowIdx).replace(/\\s*r[ée]alis[ée]\\(?e?\\)?\\s*$/i, "").trim();
        txt = txt.slice(arrowIdx + 4).trim();
      }
      txt = txt
        .replace(/^(?:[àa]\\s+programmer\\s*:?\\s*|programmer\\s+(?:une?\\s+)?)/i, "")
        .replace(/[àa] un peu plus d['’]un mois/i, "dans un peu plus d'un mois")
        .replace(/(dans un peu plus d'un mois).*$/i, "$1")
        .replace(/[\\s.]+$/, "")
        .trim();
      if (txt) txt = txt.charAt(0).toLowerCase() + txt.slice(1);
      return { geste, action: txt };
    }

    function buildMorningSecMailText(isoDate, dayEventsInput) {
      const csEvents = getMorningConsultationsForIso(isoDate, dayEventsInput);
      const lines = [
        "Salut les filles,",
        "",
        "Pouvez vous programmer :",
        ""
      ];
      csEvents.forEach(ev => {
        const prof = inferPatientCrProfile(ev);
        const master = findPatientMasterRecord(ev.patient, ev.ipp) || {};
        const civNom = (prof.civiliteNom && !prof.civiliteNom.includes("À préciser"))
          ? prof.civiliteNom
          : (ev.patient || "Patient");
        const ddnBit = prof.ddn ? ` (${prof.fem ? "née" : "né"} le ${prof.ddn})` : "";
        const ippClean = resolvePatientIpp(ev.patient, ev.ipp, master, prof);
        const ippBit = ippClean.length >= 7 ? ` — IPP ${ippClean}` : " — IPP [à compléter]";
        const { geste, action } = simplifySecActionForMail(inferSecretaryActionForCs(ev));
        const gesteBit = geste ? ` ( ${geste} )` : "";
        lines.push(`${civNom}${ddnBit}${ippBit} :${gesteBit} : ${action}`);
        lines.push("");
      });
      lines.push("merci ++");
      return lines.join("\\n");
    }

    function copyMorningSecMail(isoDate, btnEl, clickEv) {
      if (clickEv) clickEv.stopPropagation();
      const taEl = document.getElementById(`sec-mail-ta-${isoDate}`);
      const mailText = taEl ? taEl.value : buildMorningSecMailText(isoDate);
      const doFeedback = () => {
        if (!btnEl) return;
        const origHtml = btnEl.getAttribute("data-orig-html") || btnEl.innerHTML;
        if (!btnEl.getAttribute("data-orig-html")) btnEl.setAttribute("data-orig-html", origHtml);
        btnEl.classList.add("copied");
        btnEl.innerHTML = "<span>✅ Mail secrétaires copié !</span>";
        setTimeout(() => {
          btnEl.classList.remove("copied");
          btnEl.innerHTML = origHtml;
        }, 1800);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(mailText).then(doFeedback).catch(() => {
          fallbackCopyText(mailText);
          doFeedback();
        });
      } else {
        fallbackCopyText(mailText);
        doFeedback();
      }
    }

    function renderMorningSecMailCardHtml(isoDate, dayEventsInput) {
      const csEvents = getMorningConsultationsForIso(isoDate, dayEventsInput);
      if (!csEvents.length) return "";
      const isTue = isTuesdayIso(isoDate);
      const [y, m, d] = String(isoDate || "").split("-").map(Number);
      const dateStr = (y && m && d)
        ? `${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")}/${y}`
        : isoDate;
      const mailText = buildMorningSecMailText(isoDate, csEvents);
      const rowsCount = Math.min(Math.max(mailText.split("\\n").length + 1, 8), 22);
      const cardTitle = isTue
        ? `✉️ Mail récapitulatif secrétaires — Fin de journée (${dateStr})`
        : `✉️ Mail récapitulatif secrétaires — Consultations du matin (${dateStr})`;
      return `
        <div class="ev-card" style="margin-top:12px; border:1.5px solid rgba(14,165,233,0.45); background:linear-gradient(180deg, rgba(14,165,233,0.08) 0%, rgba(15,23,42,0.02) 100%);" onclick="event.stopPropagation()">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:8px;">
            <div>
              <div style="font-size:12px; font-weight:800; color:var(--primary); text-transform:uppercase; letter-spacing:0.4px;">
                ${cardTitle}
              </div>
              <div style="font-size:11px; color:var(--text-muted); margin-top:2px;">
                Condensé des suites à programmer (${csEvents.length} patient${csEvents.length > 1 ? "s" : ""}) • Destinataires : Mariana &amp; Gyslève (modifiable avant copie)
              </div>
            </div>
            <button type="button" class="bloc-toggle-btn cr-btn cr-primary" style="padding:7px 12px; font-size:12px; font-weight:800;" onclick="copyMorningSecMail('${isoDate}', this, event)">
              <span>📋 Copier le mail secrétaires</span>
            </button>
          </div>
          <textarea id="sec-mail-ta-${isoDate}" class="bloc-input" rows="${rowsCount}" style="width:100%; font-family:ui-monospace, SFMono-Regular, Menlo, monospace; font-size:11.5px; line-height:1.45; white-space:pre-wrap;">${esc(mailText)}</textarea>
        </div>
      `;
    }

    function selectDayFromCalendar(iso) {
      const [y, m, d] = iso.split("-").map(Number);
      selectedDate = new Date(y, m - 1, d, 12, 0, 0);
      setCalendarView("day");
    }

    function selectDayFromMonth(iso) {
      const [y, m, d] = iso.split("-").map(Number);
      selectedDate = new Date(y, m - 1, d, 12, 0, 0);
      renderCalendar();
    }

    // ONGLET FUSIONNÉ : ACTIVITÉ (ACTES, BIOPSIES & CONSULTATIONS DE TL OU DU SERVICE)
    let activiteScope = "mine";
    let activiteMode = "acte";
    let activiteSub = "upcoming";

    function openActiviteView(mode, sub) {
      activiteMode = mode;
      activiteSub = sub || "upcoming";
      switchTab("activite");
      syncActiviteControls();
      renderActiviteTab();
    }

    function setActiviteScope(sc) {
      activiteScope = sc;
      agendaScope = sc;
      const agMine = document.getElementById("scope-btn-mine");
      const agAll = document.getElementById("scope-btn-all");
      if (agMine) agMine.classList.toggle("scope-active", sc === "mine");
      if (agAll) agAll.classList.toggle("scope-active", sc === "all");
      updateKpis();
      syncActiviteControls();
      renderActiviteTab();
    }

    function setActiviteMode(mode) {
      activiteMode = mode;
      activiteSub = "upcoming";
      syncActiviteControls();
      renderActiviteTab();
    }

    function setActiviteSub(sub) {
      activiteSub = sub;
      renderActiviteTab();
    }

    function syncActiviteControls() {
      const btnMine = document.getElementById("act-scope-mine");
      const btnAll = document.getElementById("act-scope-all");
      if (btnMine) btnMine.classList.toggle("scope-active", activiteScope === "mine");
      if (btnAll) btnAll.classList.toggle("scope-active", activiteScope === "all");

      const modeBar = document.getElementById("activite-mode-bar");
      if (modeBar) {
        modeBar.style.display = "none";
      }
    }

    function getWeekLabelForIso(isoDate) {
      if (!isoDate) return "Date à définir";
      const [y, m, d] = isoDate.split("-").map(Number);
      const dt = new Date(y, m - 1, d, 12, 0, 0);
      const mon = getMondayOf(dt);
      const sun = new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + 6, 12, 0, 0);
      const mStr = mon.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
      const sStr = sun.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
      return `Semaine du ${mStr} au ${sStr}`;
    }

    function renderActiviteTab() {
      syncActiviteControls();
      const subEl = document.getElementById("activite-subchips");
      const container = document.getElementById("activite-list-container");
      const todayIso = dateToIso(new Date());

      if (!["upcoming", "done", "todo"].includes(activiteSub)) activiteSub = "upcoming";
      const doneLbl = activiteMode === "acte" ? "Réalisés" : "Réalisées";
      subEl.style.display = "flex";
      subEl.innerHTML = `
        <button class="chip ${activiteSub === "upcoming" ? "active" : ""}" onclick="setActiviteSub('upcoming')">À venir</button>
        <button class="chip ${activiteSub === "done" ? "active" : ""}" onclick="setActiviteSub('done')">${doneLbl}</button>
        <button class="chip ${activiteSub === "todo" ? "active" : ""}" onclick="setActiviteSub('todo')">À planifier</button>
      `;

      if (activiteSub === "todo") {
        let todoPatients = (appData.Data || []).filter(p => {
          const st = String(p["Statut"] || "").toLowerCase();
          if (!st.includes("planifier") && !st.includes("irm")) return false;
          const interv = String(p["Type d'Intervention / Suivi"] || "");
          const ech = String(p["Échéance / Rendez-vous"] || "");
          const combined = interv + " " + ech;
          if (activiteMode === "biopsie") {
            return /biopsie/i.test(combined);
          } else if (activiteMode === "cs") {
            const clean = combined.replace(/cs\\s+anesth\\w*/gi, "");
            return /(télé)?consultation|\\bcs\\b/i.test(clean);
          } else {
            if (/biopsie/i.test(combined)) return false;
            return /radiofréquence|\\brf\\b|cryo|cimento|alcoolisation|vissage|embolisation|reprise|traitement|infiltration|test\\s+anesth/i.test(combined);
          }
        });
        if (activiteScope === "mine") {
          todoPatients = todoPatients.filter(p => {
            const ref = String(p["Médecin Référent"] || "").toLowerCase();
            return ref.includes("lefevre") || ref.includes("lefèvre") || /\\btl\\b/.test(ref);
          });
        }
        const emptyTodoLbl =
          activiteMode === "biopsie" ? "Aucune biopsie à planifier." :
          activiteMode === "cs" ? "Aucune consultation à planifier." :
          "Aucun acte à planifier.";
        container.innerHTML = todoPatients.length
          ? todoPatients.map(p => renderMasterPatientCard(p)).join("")
          : `<div class="empty-state">${emptyTodoLbl}</div>`;
        return;
      }

      let evs = getAllTimedEvents().filter(e => e.category === activiteMode);
      if (activiteScope === "mine") {
        evs = evs.filter(e => e.isMine);
      }

      if (activiteSub === "upcoming") {
        evs = evs.filter(e => Boolean(e.isoDate && e.isoDate >= todayIso));
      } else if (activiteSub === "done") {
        evs = evs.filter(e => Boolean(e.isoDate && e.isoDate < todayIso));
      }

      if (evs.length === 0) {
        container.innerHTML = `<div class="empty-state">${activiteScope === "mine" ? "Aucun patient sur vos vacations dans cette catégorie." : "Aucun élément dans cette catégorie."}</div>`;
        return;
      }

      const groups = [];
      let currentLabel = null;
      let currentBucket = null;
      for (const ev of evs) {
        const lbl = getWeekLabelForIso(ev.isoDate);
        if (lbl !== currentLabel) {
          currentLabel = lbl;
          currentBucket = { label: lbl, items: [] };
          groups.push(currentBucket);
        }
        currentBucket.items.push(ev);
      }

      container.innerHTML = groups.map(g => `
        <div class="week-group-header">
          <span>${g.label}</span>
          <span class="pill pill-cs">${g.items.length} patient${g.items.length > 1 ? "s" : ""}</span>
        </div>
        ${g.items.map(ev => renderEventCard(ev, true)).join("")}
      `).join("");
    }

    // DEMANDES D'AVIS : 2 PAGES SÉPARÉES (AVIS INTERVENTIONNEL & AVIS DIAGNOSTIC)
    let avisIntervFilter = "Non répondu";
    let avisDiagFilter = "Non répondu";

    function syncAvisSortButton() {
      for (const id of ["btn-avis-interv-sort", "btn-avis-diag-sort"]) {
        const btn = document.getElementById(id);
        if (!btn) continue;
        btn.textContent = avisSortOrder === "asc" ? "🔼 Plus anciens" : "🔽 Plus récents";
        btn.title = avisSortOrder === "asc"
          ? "Ordre chronologique : du plus ancien au plus récent (cliquer pour inverser)"
          : "Ordre chronologique : du plus récent au plus ancien (cliquer pour inverser)";
      }
    }

    function syncAvisCategoryButtons() {
      const allList = appData.Demandes_avis || [];
      const intervList = allList.filter(a => getAvisCategory(a) === "interventionnel");
      const diagList = allList.filter(a => getAvisCategory(a) === "diagnostic");

      const bInt1 = document.getElementById("page-btn-interv-1");
      const bDia1 = document.getElementById("page-btn-diag-1");
      const bInt2 = document.getElementById("page-btn-interv-2");
      const bDia2 = document.getElementById("page-btn-diag-2");
      if (bInt1) bInt1.textContent = `🔪 Avis Interventionnel (${intervList.length})`;
      if (bDia1) bDia1.textContent = `🩻 Avis Diagnostic (${diagList.length}) →`;
      if (bInt2) bInt2.textContent = `← 🔪 Avis Interventionnel (${intervList.length})`;
      if (bDia2) bDia2.textContent = `🩻 Avis Diagnostic (${diagList.length})`;

      const intNon = intervList.filter(a => !isAvisAnswered(a)).length;
      const intOui = intervList.length - intNon;
      const fIntAll = document.getElementById("flt-avis-interv-all");
      const fIntNon = document.getElementById("flt-avis-interv-non");
      const fIntOui = document.getElementById("flt-avis-interv-oui");
      if (fIntAll) fIntAll.textContent = `Tous (${intervList.length})`;
      if (fIntNon) fIntNon.textContent = `Non répondu (${intNon})`;
      if (fIntOui) fIntOui.textContent = `Répondu (${intOui})`;

      const diaNon = diagList.filter(a => !isAvisAnswered(a)).length;
      const diaOui = diagList.length - diaNon;
      const fDiaAll = document.getElementById("flt-avis-diag-all");
      const fDiaNon = document.getElementById("flt-avis-diag-non");
      const fDiaOui = document.getElementById("flt-avis-diag-oui");
      if (fDiaAll) fDiaAll.textContent = `Tous (${diagList.length})`;
      if (fDiaNon) fDiaNon.textContent = `Non répondu (${diaNon})`;
      if (fDiaOui) fDiaOui.textContent = `Répondu (${diaOui})`;
    }

    function toggleAvisSortOrder() {
      avisSortOrder = avisSortOrder === "asc" ? "desc" : "asc";
      try {
        localStorage.setItem(STORAGE_AVIS_SORT_KEY, avisSortOrder);
      } catch (_) {}
      appData.Demandes_avis = sortAvisChronologically(appData.Demandes_avis, avisSortOrder);
      syncAvisSortButton();
      renderAvisTab();
    }

    function setAvisIntervFilter(flt) {
      avisIntervFilter = flt;
      const fAll = document.getElementById("flt-avis-interv-all");
      const fNon = document.getElementById("flt-avis-interv-non");
      const fOui = document.getElementById("flt-avis-interv-oui");
      if (fAll) fAll.classList.toggle("active", flt === "all");
      if (fNon) fNon.classList.toggle("active", flt === "Non répondu");
      if (fOui) fOui.classList.toggle("active", flt === "Répondu");
      renderAvisTab();
    }

    function setAvisDiagFilter(flt) {
      avisDiagFilter = flt;
      const fAll = document.getElementById("flt-avis-diag-all");
      const fNon = document.getElementById("flt-avis-diag-non");
      const fOui = document.getElementById("flt-avis-diag-oui");
      if (fAll) fAll.classList.toggle("active", flt === "all");
      if (fNon) fNon.classList.toggle("active", flt === "Non répondu");
      if (fOui) fOui.classList.toggle("active", flt === "Répondu");
      renderAvisTab();
    }

    function toggleAvisCategory(row, event) {
      if (event) event.stopPropagation();
      const rowNum = Number(row);
      let patNorm = "";
      let nextCat = "interventionnel";

      for (const a of (appData.Demandes_avis || [])) {
        if (Number(a._row) === rowNum) {
          const curCat = getAvisCategory(a);
          nextCat = curCat === "interventionnel" ? "diagnostic" : "interventionnel";
          a["Catégorie Avis"] = nextCat === "interventionnel" ? "Avis interventionnel" : "Avis diagnostic";
          patNorm = normName(a["Identité Patient"]);
        }
      }

      const catLabel = nextCat === "interventionnel" ? "Avis interventionnel" : "Avis diagnostic";
      try {
        const localAvis = JSON.parse(localStorage.getItem(STORAGE_AVIS_KEY) || "{}");
        const prev = (patNorm && localAvis[patNorm]) || localAvis[String(rowNum)] || {};
        const entry = { ...prev, category: catLabel, updated_at: new Date().toISOString() };
        localAvis[String(rowNum)] = entry;
        if (patNorm) localAvis[patNorm] = entry;
        localStorage.setItem(STORAGE_AVIS_KEY, JSON.stringify(localAvis));
      } catch (e) {}

      try {
        const cachedRaw = localStorage.getItem(STORAGE_CACHE_KEY);
        if (cachedRaw) {
          const cachedObj = JSON.parse(cachedRaw);
          if (cachedObj && cachedObj.data && Array.isArray(cachedObj.data.Demandes_avis)) {
            for (const ca of cachedObj.data.Demandes_avis) {
              if (Number(ca._row) === rowNum || (patNorm && normName(ca["Identité Patient"]) === patNorm)) {
                ca["Catégorie Avis"] = catLabel;
              }
            }
            localStorage.setItem(STORAGE_CACHE_KEY, JSON.stringify(cachedObj));
          }
        }
      } catch (e) {}

      updateKpis();
      renderAvisTab();
    }

    function renderAvisCardHtml(a) {
      const st = String(a["Statut Réponse"] || "Non répondu");
      const isRep = isAvisAnswered(a);
      const avisCat = getAvisCategory(a);
      const isInterv = avisCat === "interventionnel";
      const catBadgeHtml = `<span class="pill ${isInterv ? "pill-acte" : "pill-img"}" style="cursor:pointer;" onclick="toggleAvisCategory(${a._row}, event)" title="Cliquer pour basculer entre Avis Interventionnel et Avis Diagnostic">${isInterv ? "🔪 Avis Interventionnel" : "🩻 Avis Diagnostic"}</span>`;
      const safePatientAttr = encAttrJson(({ name: a["Identité Patient"], ipp: a["N° Dossier / IPP"] }));
      const nextStatus = isRep ? "Non répondu" : "Répondu";
      const meta = getAvisSortMeta(a);
      const dateReponse = String(a["Date Réponse"] || "").trim();
      const avisEv = {
        row: a._row || 0,
        patient: a["Identité Patient"] || "",
        ipp: a["N° Dossier / IPP"] || "",
        isoDate: meta.rawIso || "",
        category: /biopsie/i.test(String(a["Motif de l'avis / Question clinique"] || "") + " " + String(a["Décision & Suite donnée"] || "")) ? "biopsie" : "acte",
        source: "avis",
        title: a["Motif de l'avis / Question clinique"] || "Demande d'avis"
      };
      return `
        <div class="event-card" style="border-left-color:${isRep ? "var(--success)" : "var(--danger)"};">
          <div class="event-top" onclick="openPatientModal('${safePatientAttr}')">
            <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
              <span class="event-time-badge">📅 ${a["Date Demande"] || "-"}</span>
              ${catBadgeHtml}
            </div>
            <span class="pill pill-status ${isRep ? "pill-success" : "pill-danger"}" title="${st.replace(/"/g, "&quot;")}">${isRep ? "✓ Répondu" : (/attente|programm/i.test(st) ? "⏳ En attente" : "Non répondu")}</span>
          </div>
          <div class="event-patient" onclick="openPatientModal('${safePatientAttr}')">
            <span>${a["Identité Patient"] || "-"}</span>
            <span class="event-ipp">${a["N° Dossier / IPP"] && a["N° Dossier / IPP"] !== "Non spécifié" ? a["N° Dossier / IPP"] : ""}</span>
          </div>
          <div style="font-size:11.5px; color:var(--primary); font-weight:700;" onclick="openPatientModal('${safePatientAttr}')">
            ${a["Médecin Demandeur (Service)"] || "-"}
          </div>
          <div class="ev-body-txt" style="font-size:12px; margin-top:4px; font-weight:500;" onclick="openPatientModal('${safePatientAttr}')">
            ${a["Motif de l'avis / Question clinique"] || ""}
          </div>
          <div class="ev-rep-txt" style="font-size:11.5px; margin-top:4px; font-weight:600;" onclick="openPatientModal('${safePatientAttr}')">
            <strong>${formatShortDoc(a["Médecin Répondant (Radio B)"]) || "-"}${dateReponse && !dateReponse.toLowerCase().startsWith("répondu") ? ` (${dateReponse})` : ""} :</strong> ${a["Décision & Suite donnée"] || "-"}
          </div>
          <div style="margin-top:8px; display:flex; justify-content:space-between; align-items:center; gap:8px;">
            <button class="btn-icon" onclick="toggleAvisStatus(${a._row}, '${nextStatus}')">
              ${isRep ? "↩️ Non répondu" : "✅ Marquer Répondu"}
            </button>
          </div>
          ${renderBlocNotesHtml(avisEv, `avis-${a._row || 0}-`)}
        </div>
      `;
    }

    function renderSingleAvisPage(catKey, containerId, searchId, statusFilter) {
      const container = document.getElementById(containerId);
      if (!container) return;
      const q = ((document.getElementById(searchId) || {}).value || "").toLowerCase().trim();
      let list = sortAvisChronologically(appData.Demandes_avis || [], avisSortOrder)
        .filter(a => getAvisCategory(a) === catKey);
      if (statusFilter === "Répondu") {
        list = list.filter(a => isAvisAnswered(a));
      } else if (statusFilter === "Non répondu") {
        list = list.filter(a => !isAvisAnswered(a));
      }
      if (q) {
        list = list.filter(a => JSON.stringify(a).toLowerCase().includes(q));
      }
      if (list.length === 0) {
        container.innerHTML = `<div class="empty-state">Aucune demande d'avis ${catKey === "interventionnel" ? "interventionnel" : "diagnostic"} dans ce filtre.</div>`;
        return;
      }

      const dayGroups = [];
      let curDayIso = null;
      let curBucket = null;
      for (const a of list) {
        const meta = getAvisSortMeta(a);
        const dKey = meta.rawIso || "nodate";
        if (dKey !== curDayIso) {
          curDayIso = dKey;
          curBucket = { iso: meta.rawIso, label: formatDayGroupLabel(meta.rawIso), items: [] };
          dayGroups.push(curBucket);
        }
        curBucket.items.push(a);
      }

      container.innerHTML = dayGroups.map(g => `
        <div class="week-group-header">
          <span>📅 ${g.label}</span>
          <span class="pill pill-cs">${g.items.length} avis</span>
        </div>
        ${g.items.map(a => renderAvisCardHtml(a)).join("")}
      `).join("");
    }

    function renderAvisTab() {
      syncAvisSortButton();
      syncAvisCategoryButtons();
      renderSingleAvisPage("interventionnel", "avis-interv-list-container", "avis-interv-search", avisIntervFilter);
      renderSingleAvisPage("diagnostic", "avis-diag-list-container", "avis-diag-search", avisDiagFilter);
    }

    async function toggleAvisStatus(row, newStatus) {
      const savedPin = localStorage.getItem(STORAGE_PIN_KEY);
      if (!savedPin) return;
      const rowNum = Number(row);
      const repondant = "Dr LEFEVRE Thomas Jean";
      let patNorm = "";

      for (const a of (appData.Demandes_avis || [])) {
        if (Number(a._row) === rowNum) {
          a["Statut Réponse"] = newStatus;
          if (!a["Médecin Répondant (Radio B)"] || String(a["Médecin Répondant (Radio B)"]).includes("En attente") || a["Médecin Répondant (Radio B)"] === "Non spécifié") {
            a["Médecin Répondant (Radio B)"] = repondant;
          }
          patNorm = normName(a["Identité Patient"]);
        }
      }

      try {
        const localAvis = JSON.parse(localStorage.getItem(STORAGE_AVIS_KEY) || "{}");
        const prev = (patNorm && localAvis[patNorm]) || localAvis[String(rowNum)] || {};
        const entry = { ...prev, status: newStatus, repondant, updated_at: new Date().toISOString() };
        localAvis[String(rowNum)] = entry;
        if (patNorm) localAvis[patNorm] = entry;
        localStorage.setItem(STORAGE_AVIS_KEY, JSON.stringify(localAvis));
      } catch (e) {}

      try {
        const cachedRaw = localStorage.getItem(STORAGE_CACHE_KEY);
        if (cachedRaw) {
          const cachedObj = JSON.parse(cachedRaw);
          if (cachedObj && cachedObj.data && Array.isArray(cachedObj.data.Demandes_avis)) {
            for (const ca of cachedObj.data.Demandes_avis) {
              if (Number(ca._row) === rowNum || (patNorm && normName(ca["Identité Patient"]) === patNorm)) {
                ca["Statut Réponse"] = newStatus;
              }
            }
            localStorage.setItem(STORAGE_CACHE_KEY, JSON.stringify(cachedObj));
          }
        }
      } catch (e) {}

      updateKpis();
      renderAvisTab();

      const btnArrow = document.getElementById("btn-sync-arrow");
      if (btnArrow) btnArrow.classList.add("spinning");
      try {
        await callApi("set_avis_status", {
          row: rowNum,
          status: newStatus === "Répondu" ? "Répondu" : "Non répondu",
          repondant: repondant,
          pat_norm: patNorm
        });
      } catch (e) {} finally {
        if (btnArrow) btnArrow.classList.remove("spinning");
      }
    }

    // ONGLET QUESTIONS & MAILS PERSO (LIVE.FR & AP-HP)
    function openPersoView(flt = "Non répondu") {
      setPersoFilter(flt);
      switchTab("perso");
    }

    function setPersoFilter(flt) {
      persoFilter = flt;
      document.getElementById("flt-perso-all").classList.toggle("active", flt === "all");
      document.getElementById("flt-perso-non").classList.toggle("active", flt === "Non répondu");
      document.getElementById("flt-perso-oui").classList.toggle("active", flt === "Répondu");
      document.getElementById("flt-perso-live").classList.toggle("active", flt === "Live.fr");
      document.getElementById("flt-perso-aphp").classList.toggle("active", flt === "AP-HP");
      const btnRcp = document.getElementById("flt-perso-rcp");
      if (btnRcp) btnRcp.classList.toggle("active", flt === "RCP");
      const btnWa = document.getElementById("flt-perso-whatsapp");
      if (btnWa) btnWa.classList.toggle("active", flt === "WhatsApp");
      const btnIm = document.getElementById("flt-perso-imessage");
      if (btnIm) btnIm.classList.toggle("active", flt === "iMessage");
      renderPersoTab();
    }

    function renderPersoTab() {
      const container = document.getElementById("perso-list-container");
      let list = appData.Questions_perso || [];
      if (persoFilter === "Non répondu" || persoFilter === "Répondu") {
        list = list.filter(q => String(q["Statut"] || "") === persoFilter);
      } else if (["Live.fr", "AP-HP", "WhatsApp", "iMessage", "RCP"].includes(persoFilter)) {
        list = list.filter(q => String(q["Boîte Mail"] || "") === persoFilter);
      }
      if (list.length === 0) {
        container.innerHTML = `<div class="empty-state">Aucun message dans ce filtre.</div>`;
        return;
      }

      container.innerHTML = list.map((q, idx) => {
        const st = String(q["Statut"] || "Non répondu");
        const isRep = st === "Répondu";
        const box = String(q["Boîte Mail"] || "Live.fr");
        const boxPill =
          box === "AP-HP" ? "pill-aphp" :
          box === "WhatsApp" ? "pill-whatsapp" :
          box === "iMessage" ? "pill-imessage" :
          box === "RCP" ? "pill-aphp" : "pill-live";
        const boxLabel =
          box === "AP-HP" ? "🏥 AP-HP" :
          box === "WhatsApp" ? "💬 WhatsApp" :
          box === "iMessage" ? "💬 iMessage" :
          box === "RCP" ? "🧾 Mission RCP" : "📧 Live.fr";
        const nextStatus = isRep ? "Non répondu" : "Répondu";
        const emailAddr = q["Email Expéditeur"] || "";
        const subj = encodeURIComponent("RE: " + (q["Sujet / Objet"] || ""));
        const sKeyAttr = escHtmlAttr(encodeURIComponent(getPersoStableKey(q)));
        return `
          <div class="event-card" style="border-left-color:${isRep ? "var(--success)" : "var(--perso-msg)"};">
            <div class="event-top">
              <div style="display:flex; gap:6px; align-items:center;">
                <span class="event-time-badge">📅 ${q["Date"] || "-"}</span>
                <span class="pill ${boxPill}">${boxLabel}</span>
              </div>
              <span class="pill ${isRep ? "pill-success" : "pill-danger"}">${isRep ? (box === "RCP" ? "Fait" : "Répondu") : (box === "RCP" ? "À faire" : "À répondre")}</span>
            </div>
            <div class="event-patient">
              <span>${q["Sujet / Objet"] || "-"}</span>
            </div>
            <div style="font-size:11.5px; color:var(--primary); font-weight:700;">
              De : ${q["Expéditeur"] || "-"}
            </div>
            <div class="ev-body-txt" style="font-size:12.5px; margin-top:5px; font-weight:500;">
              ${q["Question / Action demandée"] || ""}
            </div>
            ${q["Date Réponse / Note"] ? `<div style="font-size:11px; color:var(--text-muted); margin-top:4px;">📌 ${q["Date Réponse / Note"]}</div>` : ""}
            ${q._statutDetail && q._statutDetail !== "Répondu" && q._statutDetail !== "Non répondu" ? `<div style="font-size:11px; color:var(--text-muted); margin-top:2px;">🏷️ ${q._statutDetail}</div>` : ""}
            <div style="margin-top:8px; display:flex; justify-content:flex-end; gap:6px;">
              ${emailAddr ? `<a class="btn-icon" style="text-decoration:none;" href="mailto:${escHtmlAttr(encodeURIComponent(emailAddr).replace(/%40/g, "@"))}?subject=${subj}">✉️ Répondre</a>` : ""}
              <button class="btn-icon" onclick="togglePersoStatus('${sKeyAttr}', '${nextStatus}')">
                ${isRep ? "↩️ Marquer À répondre" : "✅ Marquer Répondu"}
              </button>
            </div>
          </div>
        `;
      }).join("");
    }

    async function togglePersoStatus(keyOrRow, newStatus) {
      let targetKey = "";
      try {
        targetKey = decodeURIComponent(String(keyOrRow || ""));
      } catch (e) {
        targetKey = String(keyOrRow || "");
      }
      const rowNum = /^\d+$/.test(targetKey) ? Number(targetKey) : 0;
      const nowIso = new Date().toISOString();
      let savedMap = {};
      try {
        savedMap = JSON.parse(localStorage.getItem(STORAGE_PERSO_KEY) || "{}");
      } catch (e) {}
      for (const k of Object.keys(savedMap)) {
        if (/^\d+$/.test(k)) delete savedMap[k];
      }

      const statusEntry = { status: newStatus, updated_at: nowIso };
      let stableKey = targetKey.includes("__") ? targetKey : "";

      for (const item of (appData.Questions_perso || [])) {
        const itemKey = getPersoStableKey(item);
        if ((stableKey && itemKey === stableKey) || (!stableKey && rowNum > 0 && Number(item._row) === rowNum)) {
          item["Statut"] = newStatus;
          stableKey = itemKey;
        }
      }
      if (stableKey) {
        savedMap[stableKey] = statusEntry;
      }
      for (const defItem of (DEFAULT_QUESTIONS_PERSO || [])) {
        const defKey = getPersoStableKey(defItem);
        if ((stableKey && defKey === stableKey) || (!stableKey && rowNum > 0 && Number(defItem._row) === rowNum)) {
          defItem["Statut"] = newStatus;
        }
      }

      try {
        localStorage.setItem(STORAGE_PERSO_KEY, JSON.stringify(savedMap));
      } catch (e) {}

      try {
        const cachedRaw = localStorage.getItem(STORAGE_CACHE_KEY);
        if (cachedRaw) {
          const cachedObj = JSON.parse(cachedRaw);
          if (cachedObj && cachedObj.data) {
            const cleanPersoStatus = Object.assign({}, cachedObj.data.perso_status || {}, savedMap);
            for (const k of Object.keys(cleanPersoStatus)) {
              if (/^\d+$/.test(k)) delete cleanPersoStatus[k];
            }
            cachedObj.data.perso_status = cleanPersoStatus;
            localStorage.setItem(STORAGE_CACHE_KEY, JSON.stringify(cachedObj));
          }
        }
      } catch (e) {}

      updateKpis();
      renderPersoTab();

      // Synchroniser dans PropertiesService d'Apps Script pour persistance multi-appareils (iPhone / Mac) sans créer d'onglet dans le Sheet
      if (stableKey) {
        const btnArrow = document.getElementById("btn-sync-arrow");
        if (btnArrow) btnArrow.classList.add("spinning");
        try {
          await callApi("set_perso_status", { patch: { [stableKey]: statusEntry } });
        } catch (e) {} finally {
          if (btnArrow) btnArrow.classList.remove("spinning");
        }
      }
    }

    // CS & IMAGERIE
    function setCsFilter(flt) {
      csFilter = flt;
      document.getElementById("flt-cs-all").classList.toggle("active", flt === "all");
      document.getElementById("flt-cs-tl").classList.toggle("active", flt === "lef");
      document.getElementById("flt-cs-only").classList.toggle("active", flt === "cs");
      document.getElementById("flt-cs-img").classList.toggle("active", flt === "img");
      renderCsTab();
    }

    function renderCsTab() {
      const container = document.getElementById("cs-list-container");
      const allEvs = getAllTimedEvents().filter(e => e.category === "cs" || e.category === "img");
      let filtered = allEvs;
      if (csFilter === "lef") {
        filtered = allEvs.filter(e => String(e.medecin || "").toLowerCase().includes("lefevre") || String(e.medecin || "").toLowerCase().includes("lefèvre"));
      } else if (csFilter === "cs") {
        filtered = allEvs.filter(e => e.category === "cs");
      } else if (csFilter === "img") {
        filtered = allEvs.filter(e => e.category === "img");
      }
      container.innerHTML = filtered.length
        ? filtered.map(ev => renderEventCard(ev, true)).join("")
        : `<div class="empty-state">Aucun rendez-vous dans ce filtre.</div>`;
    }

    // SUIVI OPÉRATOIRE & BIOPSIES (DR T. LEFÈVRE)
    function openSuiviTab() {
      setSuiviFilter("done");
      switchTab("suivi");
    }

    function setSuiviFilter(flt) {
      suiviFilter = flt;
      ["done", "upcoming", "cs_suivi"].forEach(k => {
        const el = document.getElementById("flt-suivi-" + k);
        if (el) el.classList.toggle("active", k === flt);
      });
      renderSuiviTab();
    }

    function formatDayGroupLabel(isoDate) {
      if (!isoDate) return "Date à définir";
      const [y, m, d] = isoDate.split("-").map(Number);
      const dt = new Date(y, m - 1, d, 12, 0, 0);
      const raw = dt.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
      return raw.charAt(0).toUpperCase() + raw.slice(1);
    }

    function renderSuiviTab() {
      const container = document.getElementById("suivi-list-container");
      if (!container) return;
      const q = ((document.getElementById("suivi-search") || {}).value || "").toLowerCase().trim();
      const todayIso = dateToIso(new Date());
      const allTimed = getAllTimedEvents();

      let evs = [];
      if (suiviFilter === "cs_suivi") {
        // CS de suivi des patients traités par Dr T. Lefèvre (ou CS de suivi explicitement rattachée à un patient traité)
        const myGestesByPat = {};
        for (const g of allTimed) {
          if ((g.category === "acte" || g.category === "biopsie") && g.isMine && g.isoDate) {
            const pNorm = normName(g.patient);
            if (pNorm && (!myGestesByPat[pNorm] || g.isoDate < myGestesByPat[pNorm])) {
              myGestesByPat[pNorm] = g.isoDate;
            }
          }
        }
        evs = allTimed.filter(e => {
          if (e.category !== "cs") return false;
          const pNorm = normName(e.patient);
          const gesteIso = myGestesByPat[pNorm];
          if (gesteIso && e.isoDate && e.isoDate > gesteIso) return true;
          if (e.isMine && String(e.catActe || "").toLowerCase().includes("cs de suivi")) return true;
          return false;
        });
      } else {
        evs = allTimed.filter(e => (e.category === "acte" || e.category === "biopsie") && e.isMine);
        if (suiviFilter === "done") {
          // Strictement basé sur la date : un patient ne peut être dans Traités que si la date du bloc est arrivée ou passée
          evs = evs.filter(e => Boolean(e.isoDate && e.isoDate <= todayIso));
        } else if (suiviFilter === "upcoming") {
          evs = evs.filter(e => !e.isoDate || e.isoDate > todayIso);
        }
      }

      if (q) {
        evs = evs.filter(e => {
          const entry = getSuiviEntry(e);
          const hay = `${e.patient} ${e.ipp} ${e.title} ${e.remarques} ${entry.materiel} ${entry.remarques} ${entry.anapath} ${entry.suivi_cs}`.toLowerCase();
          return hay.includes(q);
        });
      }

      if (evs.length === 0) {
        const emptyMsg =
          suiviFilter === "done" ? "Aucun patient traité à ce jour." :
          suiviFilter === "cs_suivi" ? "Aucune CS de suivi programmée pour vos patients traités." :
          "Aucun geste programmé à venir.";
        container.innerHTML = `<div class="empty-state">${emptyMsg}</div>`;
        return;
      }

      // Regroupement avec distinction claire par jour
      const dayGroups = [];
      let curDayIso = null;
      let curBucket = null;
      for (const ev of evs) {
        const dKey = ev.isoDate || "nodate";
        if (dKey !== curDayIso) {
          curDayIso = dKey;
          curBucket = { iso: ev.isoDate, label: formatDayGroupLabel(ev.isoDate), items: [] };
          dayGroups.push(curBucket);
        }
        curBucket.items.push(ev);
      }

      const unitWord = suiviFilter === "cs_suivi" ? "CS" : "geste";
      container.innerHTML = dayGroups.map(g => `
        <div class="week-group-header">
          <span>📅 ${g.label}</span>
          <span class="pill pill-cs">${g.items.length} ${unitWord}${g.items.length > 1 && unitWord === "geste" ? "s" : ""}</span>
        </div>
        ${g.items.map(ev => renderEventCard(ev, false, true)).join("")}
      `).join("");
    }

    // PATIENTS
    function setPatientFilter(flt) {
      patientFilter = flt;
      document.getElementById("flt-pat-all").classList.toggle("active", flt === "all");
      document.getElementById("flt-pat-todo").classList.toggle("active", flt === "À planifier");
      document.getElementById("flt-pat-irm").classList.toggle("active", flt === "En attente IRM");
      document.getElementById("flt-pat-plan").classList.toggle("active", flt === "Planifié");
      renderPatientsTab();
    }

    function renderMasterPatientCard(p) {
      const st = String(p["Statut"] || "À planifier");
      const pillClass = st === "Planifié" ? "pill-success" : (st.includes("IRM") ? "pill-warn" : "pill-danger");
      const anticoag = detectAnticoagAlert(`${p["Coordonnées / DDN"]} ${p["Instructions & Remarques Cliniques"]}`);
      const safePatientAttr = encAttrJson(({ name: p["Identité Patient"], ipp: p["N° Dossier / IPP"] }));
      const intervTxt = String(p["Type d'Intervention / Suivi"] || "");
      const isPureDiagMaster = /\b(scanner|tdm|irm|pelvimétrie)\b/i.test(intervTxt) && !/\b(biopsie|microbiopsie|radiofréquence|rf\b|cryo|cimento|vertébro|vissage|alcoolisation|ect\b|électrochimio|infiltration|arthrographie|ponction|test\s+anesth|consultation|téléconsultation|télé-cs|\bcs\b|suivi\s+post)\b/i.test(intervTxt);

      if (isPureDiagMaster) {
        const ippVal = p["N° Dossier / IPP"] && p["N° Dossier / IPP"] !== "Non spécifié" ? p["N° Dossier / IPP"] : "";
        return `
          <div class="event-card type-img type-img-compact" onclick="openPatientModal('${safePatientAttr}')">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
              <div style="display:flex; align-items:center; gap:5px; min-width:0; flex:1;">
                <span style="font-size:11.5px; font-weight:800; color:var(--text); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${p["Identité Patient"]}</span>
                <span style="font-size:11px; color:var(--text-muted); font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">— ${intervTxt}</span>
              </div>
              <div style="display:flex; align-items:center; gap:4px; flex-shrink:0;">
                ${ippVal ? `<span class="event-ipp" style="font-size:9.5px; padding:0 5px;">${ippVal}</span>` : ""}
                <span class="pill ${pillClass}" style="font-size:8.5px; padding:1px 6px;">${st}</span>
              </div>
            </div>
          </div>
        `;
      }

      const patEv = {
        row: p._row || 0,
        patient: p["Identité Patient"] || "",
        ipp: p["N° Dossier / IPP"] || "",
        isoDate: "",
        category: /biopsie/i.test(intervTxt) ? "biopsie" : "acte",
        title: intervTxt
      };
      const patPrefix = `pat-${currentTab || "doss"}-${p._row || 0}-${normName(patEv.patient).slice(0, 6)}-`;

      return `
        <div class="event-card" onclick="openPatientModal('${safePatientAttr}')">
          <div class="event-top">
            <span class="event-ipp">${p["N° Dossier / IPP"] && p["N° Dossier / IPP"] !== "Non spécifié" ? p["N° Dossier / IPP"] : "Sans IPP"}</span>
            <span class="pill ${pillClass}">${st}</span>
          </div>
          <div class="event-patient"><span>${p["Identité Patient"]}</span></div>
          <div class="event-title">${intervTxt || "-"}</div>
          <div style="font-size:11.5px; color:var(--primary); font-weight:600; margin-top:3px;">
            📅 ${p["Échéance / Rendez-vous"] || "-"}
          </div>
          ${renderBlocNotesHtml(patEv, patPrefix)}
        </div>
      `;
    }

    function renderPatientsTab() {
      const container = document.getElementById("patients-list-container");
      const q = (document.getElementById("patient-search").value || "").toLowerCase().trim();
      let list = appData.Data || [];
      if (patientFilter !== "all") list = list.filter(p => String(p["Statut"] || "") === patientFilter);
      if (q) list = list.filter(p => JSON.stringify(p).toLowerCase().includes(q));
      container.innerHTML = list.length
        ? list.map(p => renderMasterPatientCard(p)).join("")
        : `<div class="empty-state">Aucun patient trouvé.</div>`;
    }

    // MODAL PATIENT
    function openPatientModal(encodedInfo) {
      const info = JSON.parse(decodeURIComponent(encodedInfo));
      const master = findPatientMasterRecord(info.name, info.ipp) || {};
      const allEvs = getAllTimedEvents().filter(e => {
        if (e.category === "mail-rdv") return false;
        const mIpp = String(info.ipp || "").replace(/[^0-9]/g, "");
        const eIpp = String(e.ipp || "").replace(/[^0-9]/g, "");
        if (mIpp && mIpp.length >= 7 && mIpp === eIpp) return true;
        return normName(e.patient) === normName(info.name);
      });

      const name = master["Identité Patient"] || info.name || "Patient";
      const ipp = master["N° Dossier / IPP"] || info.ipp || "Non spécifié";
      const coord = master["Coordonnées / DDN"] || "-";
      const interv = master["Type d'Intervention / Suivi"] || "-";
      const echeance = master["Échéance / Rendez-vous"] || "-";
      const corresp = master["Médecin correspondant"] || "-";
      const refDoc = master["Médecin Référent"] || "-";
      const remarques = master["Instructions & Remarques Cliniques"] || "-";

      const phoneMatch = coord.match(/(?:\\+?\\d[\\d.\\-\\s]{7,14}\\d)/);
      const emailMatch = coord.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}/);
      const anticoag = detectAnticoagAlert(`${coord} ${remarques}`);

      const rdvTimelineHtml = allEvs.length > 0
        ? allEvs.map(ev => {
            const sDoc = formatShortDoc(ev.medecin);
            const sLieu = formatShortLieu(ev);
            const metaParts = [sDoc, sLieu].filter(Boolean).join(" · ");
            return `
            <div style="padding:7px 10px; border-radius:9px; background:var(--bg-elevated); margin-bottom:5px; display:flex; justify-content:space-between; align-items:center;">
              <div>
                <div style="font-size:12px; font-weight:700;">${ev.dateStr} à ${ev.horaire} — ${ev.title}</div>
                ${metaParts ? `<div style="font-size:10.5px; color:var(--text-muted);">${metaParts}</div>` : ""}
              </div>
              <span class="pill pill-${ev.category}">${ev.badgeLabel === "Consult" ? "CS" : ev.badgeLabel}</span>
            </div>
          `;
          }).join("")
        : `<div style="font-size:12px; color:var(--text-muted);">${echeance}</div>`;

      const csEvs = allEvs.filter(e => e.category === "cs");
      const primaryModalEv = allEvs.find(e => e.category === "biopsie" || e.category === "acte") || (csEvs.length ? csEvs[csEvs.length - 1] : null) || allEvs[0] || {
        row: master._row || 0,
        patient: name,
        ipp: ipp,
        isoDate: "",
        category: /biopsie/i.test(interv) ? "biopsie" : "acte",
        title: interv
      };
      const modalBlocHtml = renderBlocNotesHtml(primaryModalEv, "modal-");
      const safeModalEvMeta = encAttrJson((primaryModalEv));
      const initialAnticoagText = buildAnticoagProtocolTextForEvent(primaryModalEv, null);
      const detectedMedsLabel = inferAnticoagMedsFromText(`${coord} ${remarques}`).map(k => ANTICOAG_MEDS[k]?.shortName || k).join(" + ");
      const medOptionsHtml = `<option value="">Auto (${escHtmlAttr(detectedMedsLabel)})</option>` +
        Object.entries(ANTICOAG_MEDS).map(([k, v]) => `<option value="${k}">${escHtmlAttr(v.shortName)}</option>`).join("");

      document.getElementById("modal-body").innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:8px;">
          <div>
            <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;">
              <h2 style="margin:0; font-size:18px;">${name}</h2>
              ${anticoag ? `<span class="alert-anticoag" onclick="const b=document.getElementById('modal-anticoag-block'); if(b){ b.open=!b.open; if(b.open) b.scrollIntoView({behavior:'smooth', block:'nearest'}); }" style="margin:0; padding:2px 8px; font-size:10.5px; display:inline-flex; align-items:center; gap:4px; border-radius:999px; cursor:pointer;" title="Vigilance Anticoagulant / Hémostase${detectedMedsLabel ? ' (' + escHtmlAttr(detectedMedsLabel) + ')' : ''} — cliquer pour afficher les consignes">🩸 Hémostase${detectedMedsLabel ? ` · ${escHtmlAttr(detectedMedsLabel)}` : ""}</span>` : ""}
            </div>
            <div style="font-size:12px; color:var(--primary); font-family:monospace; margin-top:2px;">IPP : ${ipp}</div>
          </div>
          <button class="btn-icon" onclick="closeModal()">✕</button>
        </div>

        <div class="quick-actions">
          ${ipp && ipp !== "Non spécifié" ? `<button class="action-btn primary" onclick="copyText(${escHtmlAttr(JSON.stringify(String(ipp)))}, this)">📋 Copier IPP</button>` : ""}
          ${phoneMatch ? `<a class="action-btn" href="tel:${phoneMatch[0].replace(/[^0-9+]/g, '')}">📞 Appeler</a>` : ""}
          ${emailMatch ? `<a class="action-btn" href="mailto:${emailMatch[0]}">✉️ Email</a>` : ""}
          ${!anticoag ? `<button class="action-btn" onclick="const b=document.getElementById('modal-anticoag-block'); b.style.display='block'; b.open=true; this.style.display='none';">🩸 Anticoag</button>` : ""}
        </div>

        ${modalBlocHtml ? `<div style="margin-bottom:10px;">${modalBlocHtml}</div>` : ""}

        <details id="modal-anticoag-block" class="detail-block anticoag-fold" style="display:${anticoag ? "block" : "none"};">
          <summary><span>🩸 Gestion anticoagulant${detectedMedsLabel ? ` · ${escHtmlAttr(detectedMedsLabel)}` : ""}</span><span class="af-chev">▸</span></summary>
          <div class="af-body">
            <div class="af-tools">
              <select id="modal-anticoag-med" class="bloc-input" style="margin:0; padding:5px 8px; font-size:13px; width:auto; flex:1; min-width:0;" onchange="refreshModalAnticoagPreview('${safeModalEvMeta}')">${medOptionsHtml}</select>
              <button type="button" class="bloc-save-btn" style="background:#DC2626; padding:6px 12px; font-size:13px;" onclick="copyModalAnticoagText('${safeModalEvMeta}', this)">📋 Copier</button>
            </div>
            <div id="modal-anticoag-preview" class="anticoag-preview" data-raw="${escHtmlAttr(initialAnticoagText)}">${formatAnticoagPreviewHtml(initialAnticoagText)}</div>
          </div>
        </details>

        <div class="detail-block">
          <div class="detail-label">Indication & Geste</div>
          <div class="detail-value"><strong>${interv}</strong></div>
        </div>
        <div class="detail-block">
          <div class="detail-label">Rendez-vous</div>
          <div class="detail-value">${rdvTimelineHtml}</div>
        </div>
        <div class="detail-block">
          <div class="detail-label">Notes cliniques</div>
          <div class="detail-value">${remarques}</div>
        </div>
        <div class="detail-block">
          <div class="detail-label">Coordonnées & Traitements</div>
          <div class="detail-value">${coord}</div>
        </div>
        <div class="detail-block">
          <div class="detail-label">Correspondant & Référent</div>
          <div class="detail-value">Demandeur : ${corresp}<br>Référent : ${formatShortDoc(refDoc) || refDoc}</div>
        </div>
      `;
      document.getElementById("patient-modal").classList.add("open");
    }

    function formatAnticoagPreviewHtml(text) {
      return String(text || "").split("\\n").filter(l => l.trim()).map((l, i) => {
        const safe = escHtmlAttr(l.trim());
        if (/^•/.test(l.trim())) {
          return `<div class="ap-line">${safe.replace(/^(•\\s*)([^:]+:)/, "$1<b>$2</b>")}</div>`;
        }
        return i === 0 ? `<div class="ap-title">${safe}</div>` : `<div class="ap-line">${safe}</div>`;
      }).join("");
    }

    function refreshModalAnticoagPreview(encodedEvMeta) {
      let ev = {};
      try { ev = JSON.parse(decodeURIComponent(encodedEvMeta)); } catch (_) {}
      const medSel = document.getElementById("modal-anticoag-med")?.value || null;
      const box = document.getElementById("modal-anticoag-preview");
      if (box) {
        const txt = buildAnticoagProtocolTextForEvent(ev, medSel || null);
        box.dataset.raw = txt;
        box.innerHTML = formatAnticoagPreviewHtml(txt);
      }
    }

    function copyModalAnticoagText(encodedEvMeta, btnEl) {
      const box = document.getElementById("modal-anticoag-preview");
      const rawTxt = box ? (box.dataset.raw || box.textContent) : "";
      if (rawTxt) {
        copyToClipboardText(rawTxt);
        if (btnEl) {
          const orig = btnEl.innerHTML;
          btnEl.innerHTML = "✅ Copié !";
          setTimeout(() => { btnEl.innerHTML = orig; }, 1500);
        }
        return;
      }
      copyPatientAnticoag(encodedEvMeta, btnEl, null);
    }

    function closeModal() {
      document.getElementById("patient-modal").classList.remove("open");
      renderCurrentTab();
    }

    function copyText(txt, btnEl) {
      navigator.clipboard.writeText(txt);
      const orig = btnEl.innerHTML;
      btnEl.innerHTML = "✅ Copié !";
      setTimeout(() => { btnEl.innerHTML = orig; }, 1400);
    }

    function updateBottomKpiActiveState() {
      const kActes = document.getElementById("kpi-box-actes");
      const kBio = document.getElementById("kpi-box-biopsies");
      const kCs = document.getElementById("kpi-box-cs");
      const kAvisInterv = document.getElementById("kpi-box-avis-interv");
      const kAvisDiag = document.getElementById("kpi-box-avis-diag");
      const kPerso = document.getElementById("kpi-box-perso");
      if (kActes) kActes.classList.toggle("active", currentTab === "activite" && activiteMode === "acte");
      if (kBio) kBio.classList.toggle("active", currentTab === "activite" && activiteMode === "biopsie");
      if (kCs) kCs.classList.toggle("active", currentTab === "activite" && activiteMode === "cs");
      if (kAvisInterv) kAvisInterv.classList.toggle("active", currentTab === "avis-interv");
      if (kAvisDiag) kAvisDiag.classList.toggle("active", currentTab === "avis-diag");
      if (kPerso) kPerso.classList.toggle("active", currentTab === "perso");
    }

    let annuaireCatFilter = "all";
    let annuaireCategoriesList = ["all"];
    const STORAGE_CUSTOM_ANNUAIRE_KEY = "cochin_custom_annuaire_v1";
    let liveRemoteAnnuaire = null;

    function esc(s) {
      return escHtmlAttr(s);
    }

    function normalizeAnnuaireKey(str) {
      return String(str || "")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\\u0300-\\u036f]/g, "")
        .replace(/[^a-z0-9]/g, "");
    }

    function deriveCochinPhoneAndPoste(phoneInput, posteInput) {
      let phone = String(phoneInput || "").trim();
      let poste = String(posteInput || "").trim();
      if (!phone && poste) {
        const m5 = poste.match(/\\b1(\\d{2})(\\d{2})\\b/);
        if (m5) phone = `01 58 41 ${m5[1]} ${m5[2]}`;
      }
      if (!poste && phone) {
        const digits = phone.replace(/\\D/g, "");
        if (digits.length === 10 && digits.startsWith("015841")) {
          poste = "1" + digits.slice(6);
        } else if (/^1\\d{4}$/.test(digits)) {
          poste = digits;
          phone = `01 58 41 ${digits.slice(1, 3)} ${digits.slice(3, 5)}`;
        }
      }
      return { phone, poste };
    }

    function getAllAnnuaireEntries() {
      let custom = [];
      try {
        custom = JSON.parse(localStorage.getItem(STORAGE_CUSTOM_ANNUAIRE_KEY) || "[]");
      } catch (e) { custom = []; }

      const baseList = Array.isArray(COCHIN_ANNUAIRE) ? COCHIN_ANNUAIRE : [];
      const remoteList = Array.isArray(liveRemoteAnnuaire) ? liveRemoteAnnuaire : [];

      const byId = new Map();
      const nameToId = new Map();
      const order = [];

      function upsertEntry(raw, isCustomOverride) {
        if (!raw || typeof raw !== "object") return;
        const name = String(raw.name || "").trim();
        if (!name) return;
        const normName = normalizeAnnuaireKey(name);
        let id = String(raw.id || "").trim();
        if (!id && normName && nameToId.has(normName)) {
          id = nameToId.get(normName);
        }
        if (!id) {
          id = "tel-" + (normName || Date.now());
        }
        if (raw.deleted) {
          byId.delete(id);
          return;
        }
        const derived = deriveCochinPhoneAndPoste(raw.phone, raw.poste || raw.short);
        const merged = Object.assign({}, byId.get(id) || {}, raw, {
          id,
          name,
          category: raw.category || (byId.get(id) && byId.get(id).category) || "Radiologie B — Secrétariats & Consoles",
          role: raw.role !== undefined ? raw.role : ((byId.get(id) && byId.get(id).role) || ""),
          phone: derived.phone || (byId.get(id) && byId.get(id).phone) || "",
          poste: derived.poste || (byId.get(id) && (byId.get(id).poste || byId.get(id).short)) || "",
          short: derived.poste || (byId.get(id) && (byId.get(id).poste || byId.get(id).short)) || "",
          email: String(raw.email !== undefined ? raw.email : ((byId.get(id) && byId.get(id).email) || "")).replace(/\[at\]/g, String.fromCharCode(64)),
          building: raw.building || (byId.get(id) && byId.get(id).building) || "",
          fax: raw.fax || (byId.get(id) && byId.get(id).fax) || ""
        });
        if (isCustomOverride) merged.custom = true;
        if (!byId.has(id)) order.push(id);
        byId.set(id, merged);
        if (normName) nameToId.set(normName, id);
      }

      baseList.forEach(item => upsertEntry(item, false));
      remoteList.forEach(item => upsertEntry(item, false));
      // Les entrées personnalisées ou modifiées remplacent systématiquement l'ancien numéro
      custom.slice().reverse().forEach(item => upsertEntry(item, true));

      const customIds = new Set(custom.filter(x => !x.deleted).map(x => x.id));
      const topCustom = order.filter(id => byId.has(id) && customIds.has(id) && String(id).startsWith("cust_")).reverse();
      const rest = order.filter(id => byId.has(id) && !topCustom.includes(id));
      return [...topCustom, ...rest].map(id => byId.get(id));
    }

    async function syncLiveAnnuaireJson() {
      const urls = [
        "./cochin_annuaire.json?t=" + Date.now(),
        "https://mrthomaslef.github.io/guide-interne-cochin-os/annuaire/annuaire-data.json?t=" + Date.now()
      ];
      const mergedRemote = [];
      for (const u of urls) {
        try {
          const resp = await fetch(u, { cache: "no-store" });
          if (resp.ok) {
            const arr = await resp.json();
            if (Array.isArray(arr)) mergedRemote.push(...arr);
          }
        } catch (_) {}
      }
      if (mergedRemote.length > 0) {
        liveRemoteAnnuaire = mergedRemote;
        if (currentTab === "annuaire") renderAnnuaireTab();
      }
    }

    function setAnnuaireCategory(cat) {
      annuaireCatFilter = cat;
      renderAnnuaireTab();
    }

    function setAnnuaireCategoryIdx(idx) {
      annuaireCatFilter = annuaireCategoriesList[idx] || "all";
      renderAnnuaireTab();
    }

    function copyAnnuaireEmail(btn, emailStr) {
      if (!emailStr) return;
      const done = () => {
        const orig = btn.innerHTML;
        btn.innerHTML = `✅ Copié : ${esc(emailStr)}`;
        btn.style.borderColor = "#10B981";
        btn.style.color = "#10B981";
        setTimeout(() => {
          btn.innerHTML = orig;
          btn.style.borderColor = "";
          btn.style.color = "";
        }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(emailStr).then(done).catch(() => {
          const ta = document.createElement("textarea");
          ta.value = emailStr;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
          done();
        });
      } else {
        const ta = document.createElement("textarea");
        ta.value = emailStr;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        done();
      }
    }

    function renderAnnuaireTab() {
      const container = document.getElementById("annuaire-list-container");
      const chipsContainer = document.getElementById("annuaire-cat-chips");
      if (!container) return;

      const entries = getAllAnnuaireEntries();
      annuaireCategoriesList = ["all", ...Array.from(new Set(entries.map(e => e.category).filter(Boolean)))];
      if (annuaireCatFilter !== "all" && !annuaireCategoriesList.includes(annuaireCatFilter)) {
        annuaireCatFilter = "all";
      }
      if (chipsContainer) {
        chipsContainer.innerHTML = annuaireCategoriesList.map((cat, idx) => {
          const count = cat === "all" ? entries.length : entries.filter(e => e.category === cat).length;
          const shortCat = cat === "all"
            ? `Tous (${count})`
            : `${cat.replace("Radiologie B — ", "Radio B : ").replace("Services Partenaires ", "Partenaires ")
                .replace("RCP & Staffs Multidisciplinaires Cochin", "RCP & Staffs")
                .replace("Laboratoires, Pharmacie & Administration (DAM)", "Labos / Pharmacie / DAM")} (${count})`;
          return `<button class="chip ${annuaireCatFilter === cat ? 'active' : ''}" onclick="setAnnuaireCategoryIdx(${idx})">${esc(shortCat)}</button>`;
        }).join("");
      }

      const q = (document.getElementById("annuaire-search")?.value || "").trim().toLowerCase();
      const qDigits = q.replace(/\\s+/g, "");
      const filtered = entries.filter(e => {
        if (annuaireCatFilter !== "all" && e.category !== annuaireCatFilter) return false;
        if (!q) return true;
        const posteStr = e.poste || e.short || "";
        const hay = `${e.name || ""} ${e.role || ""} ${e.phone || ""} ${posteStr} ${e.email || ""} ${e.building || ""} ${e.fax || ""} ${e.category || ""}`.toLowerCase();
        const hayDigits = hay.replace(/\\s+/g, "");
        return hay.includes(q) || (qDigits.length >= 3 && hayDigits.includes(qDigits));
      });

      if (!filtered.length) {
        container.innerHTML = `<div class="empty-state">Aucun numéro trouvé pour cette recherche.</div>`;
        return;
      }

      const grouped = {};
      filtered.forEach(e => {
        const c = e.category || "Autres";
        if (!grouped[c]) grouped[c] = [];
        grouped[c].push(e);
      });

      let html = "";
      Object.keys(grouped).forEach(cat => {
        html += `<div style="margin-bottom:14px;">
          <div style="font-size:11px; font-weight:800; text-transform:uppercase; letter-spacing:0.6px; color:var(--primary); margin:10px 0 6px 2px;">${esc(cat)} (${grouped[cat].length})</div>
          <div style="display:flex; flex-direction:column; gap:6px;">`;
        grouped[cat].forEach(item => {
          const posteStr = item.poste || item.short || "";
          const displayPhone = item.phone || posteStr || "";
          const rawTel = String(item.phone || "").replace(/[^0-9+]/g, "");
          const canCall = rawTel.length >= 10;
          const safeId = esc(item.id || "");
          const roleParts = String(item.role || "").split(/\s+•\s+/).map(s => s.trim()).filter(Boolean);
          const roleHasNumbers = roleParts.length > 1 && roleParts.filter(p => /:\s*[^:]*\d{4,}/.test(p)).length >= 2;
          const emailList = String(item.email || "").split(/[\/,;]+/).map(s => s.trim()).filter(Boolean);
          html += `
            <div class="ann-card">
              <div class="ann-main">
                <div style="font-size:13px; font-weight:700; color:var(--text); display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                  <span>${esc(item.name)}</span>
                  ${item.custom ? `<span class="pill pill-success" style="font-size:9px; padding:1px 6px;">MAJ / Perso</span>` : ``}
                </div>
                ${roleParts.length > 1
                  ? `<ul class="ann-role-list">${roleParts.map(p => {
                      const m = p.match(/^(.*?)\s*:\s*([^:]+)$/);
                      return m ? `<li>${esc(m[1])} : <strong>${esc(m[2])}</strong></li>` : `<li>${esc(p)}</li>`;
                    }).join("")}</ul>`
                  : `<div style="font-size:11px; color:var(--text-muted); margin-top:2px;">${esc(item.role || "")}</div>`}
                ${(item.building || item.fax) ? `
                  <div style="font-size:10px; color:var(--text-muted); margin-top:3px; display:flex; gap:8px; flex-wrap:wrap; opacity:0.85;">
                    ${item.building ? `<span>📍 ${esc(item.building)}</span>` : ``}
                    ${item.fax ? `<span>📠 Fax : ${esc(item.fax)}</span>` : ``}
                  </div>
                ` : ``}
                ${emailList.length ? `
                  <div style="display:flex; gap:5px; flex-wrap:wrap; margin-top:5px;">
                    ${emailList.map(em => `
                      <button type="button" onclick="copyAnnuaireEmail(this, '${esc(em)}')" title="Cliquer pour copier l'email" style="background:var(--bg-elevated); border:1px solid var(--border); border-radius:6px; color:var(--primary); font-size:10.5px; font-weight:600; padding:2px 7px; cursor:pointer; display:inline-flex; align-items:center; gap:4px;">
                        ✉️ <span style="user-select:all;">${esc(em)}</span> 📋
                      </button>
                    `).join("")}
                  </div>
                ` : ``}
              </div>
              <div class="ann-actions">
                ${canCall
                  ? `<a href="tel:${rawTel}" class="ann-call-btn">📞 ${esc(displayPhone)}</a>`
                  : `<span class="ann-dect-badge">📟 ${esc(displayPhone)}</span>`
                }
                <div class="ann-actions-row">
                  ${(posteStr && !roleHasNumbers) ? `<span class="ann-short-badge">Poste / DECT : <strong>${esc(posteStr)}</strong></span>` : ``}
                  <button onclick="openEditAnnuaireModal('${safeId}')" title="Modifier / Mettre à jour ce numéro" style="background:var(--bg-elevated); border:1px solid var(--border); border-radius:6px; color:var(--text-muted); font-size:10px; cursor:pointer; padding:2px 6px;">✏️</button>
                  ${item.custom ? `<button onclick="deleteCustomAnnuaireEntry('${safeId}')" title="Réinitialiser / Supprimer" style="background:none; border:none; color:var(--danger); font-size:11px; cursor:pointer; padding:0 4px;">✕</button>` : ``}
                </div>
              </div>
            </div>`;
        });
        html += `</div></div>`;
      });
      container.innerHTML = html;
    }

    function openAddAnnuaireModal(editEntry = null) {
      const body = document.getElementById("modal-body");
      if (!body) return;
      const isEdit = !!(editEntry && editEntry.id);
      const curCat = (editEntry && editEntry.category) || "Radiologie B — Secrétariats & Consoles";
      const cats = [
        "Radiologie B — Secrétariats & Consoles",
        "Radiologie B — Équipe Médicale (Chefs & Seniors)",
        "Services Partenaires (Ortho, Rhumato, Anesth, Anapath)",
        "RCP & Staffs Multidisciplinaires Cochin",
        "Laboratoires, Pharmacie & Administration (DAM)"
      ];
      body.innerHTML = `
        <div style="font-size:16px; font-weight:800; color:var(--text); margin-bottom:12px;">
          ${isEdit ? "✏️ Mettre à jour le numéro" : "➕ Ajouter ou mettre à jour un numéro"}
        </div>
        <input id="new-ann-id" type="hidden" value="${esc(isEdit ? editEntry.id : "")}" />
        <div style="display:flex; flex-direction:column; gap:10px;">
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Nom / Salle / Correspondant *</label>
            <input id="new-ann-name" type="text" class="search-input" style="padding-left:12px;" value="${esc(editEntry ? editEntry.name : "")}" placeholder="Ex: Dr Hippolyte Monnier / Console Scanner..." />
          </div>
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Catégorie</label>
            <select id="new-ann-cat" class="search-input" style="padding-left:12px;">
              ${cats.map(c => `<option value="${esc(c)}" ${c === curCat ? "selected" : ""}>${esc(c)}</option>`).join("")}
            </select>
          </div>
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Poste abrégé 5 chiffres / DECT (converti auto en 01 58 41 XX XX)</label>
            <input id="new-ann-short" type="text" class="search-input" style="padding-left:12px;" value="${esc(editEntry ? (editEntry.poste || editEntry.short || "") : "")}" placeholder="Ex: DECT 12503 ou 12483" />
          </div>
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Numéro complet (ex: 01 58 41 XX XX)</label>
            <input id="new-ann-phone" type="text" class="search-input" style="padding-left:12px;" value="${esc(editEntry ? (editEntry.phone || "") : "")}" placeholder="Ex: 01 58 41 25 03 (auto si poste 1XXXX renseigné)" />
          </div>
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Email(s) AP-HP (séparés par / si plusieurs)</label>
            <input id="new-ann-email" type="text" class="search-input" style="padding-left:12px;" value="${esc(editEntry ? (editEntry.email || "") : "")}" placeholder="Ex: prenom.nom (aphp.fr)" />
          </div>
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Fonction / Détails</label>
            <input id="new-ann-role" type="text" class="search-input" style="padding-left:12px;" value="${esc(editEntry ? (editEntry.role || "") : "")}" placeholder="Ex: CCA Radio B / Sous-sol Pavillon Ollier" />
          </div>
          <div>
            <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:4px;">Bâtiment / Localisation</label>
            <input id="new-ann-building" type="text" class="search-input" style="padding-left:12px;" value="${esc(editEntry ? (editEntry.building || "") : "")}" placeholder="Ex: Bâtiment Ollier / Albarran" />
          </div>
          <div style="display:flex; gap:8px; margin-top:6px;">
            <button class="chip" style="flex:1; padding:10px; text-align:center;" onclick="closeModal()">Annuler</button>
            <button class="chip active" style="flex:1; padding:10px; text-align:center; border:none; cursor:pointer;" onclick="saveNewAnnuaireEntry()">Enregistrer</button>
          </div>
        </div>
      `;
      document.getElementById("patient-modal").classList.add("open");
    }

    function openEditAnnuaireModal(id) {
      const entry = getAllAnnuaireEntries().find(x => x.id === id);
      if (entry) openAddAnnuaireModal(entry);
    }

    function saveNewAnnuaireEntry() {
      const existingId = (document.getElementById("new-ann-id")?.value || "").trim();
      const name = (document.getElementById("new-ann-name")?.value || "").trim();
      const category = document.getElementById("new-ann-cat")?.value || "Radiologie B — Secrétariats & Consoles";
      const rawPhone = (document.getElementById("new-ann-phone")?.value || "").trim();
      const rawShort = (document.getElementById("new-ann-short")?.value || "").trim();
      const email = (document.getElementById("new-ann-email")?.value || "").trim();
      const role = (document.getElementById("new-ann-role")?.value || "").trim();
      const building = (document.getElementById("new-ann-building")?.value || "").trim();

      const derived = deriveCochinPhoneAndPoste(rawPhone, rawShort);
      if (!name || (!derived.phone && !derived.poste && !email)) {
        alert("Veuillez renseigner le nom ainsi qu'un numéro, poste/DECT ou email.");
        return;
      }

      let targetId = existingId;
      if (!targetId) {
        const norm = normalizeAnnuaireKey(name);
        const match = (COCHIN_ANNUAIRE || []).find(x => normalizeAnnuaireKey(x.name) === norm);
        if (match && match.id) targetId = match.id;
      }
      if (!targetId) targetId = "cust_" + Date.now();

      let custom = [];
      try { custom = JSON.parse(localStorage.getItem(STORAGE_CUSTOM_ANNUAIRE_KEY) || "[]"); } catch (e) { custom = []; }
      custom = custom.filter(x => x.id !== targetId && normalizeAnnuaireKey(x.name) !== normalizeAnnuaireKey(name));
      custom.unshift({
        id: targetId,
        category,
        name,
        role: role || "Mise à jour annuaire",
        phone: derived.phone,
        poste: derived.poste,
        short: derived.poste,
        email,
        building: building || "Hôpital Cochin",
        custom: true,
        updated_at: new Date().toISOString()
      });
      localStorage.setItem(STORAGE_CUSTOM_ANNUAIRE_KEY, JSON.stringify(custom));
      closeModal();
      renderAnnuaireTab();
    }

    function deleteCustomAnnuaireEntry(id) {
      let custom = [];
      try { custom = JSON.parse(localStorage.getItem(STORAGE_CUSTOM_ANNUAIRE_KEY) || "[]"); } catch (e) { custom = []; }
      custom = custom.filter(x => x.id !== id);
      localStorage.setItem(STORAGE_CUSTOM_ANNUAIRE_KEY, JSON.stringify(custom));
      renderAnnuaireTab();
    }

    const STORAGE_THEME_KEY = "cochin_theme_v1";

    function syncThemeButtonIcon() {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      const moon = document.getElementById("icon-theme-moon");
      const sun = document.getElementById("icon-theme-sun");
      const btn = document.getElementById("btn-theme-toggle");
      if (moon) moon.style.display = isDark ? "none" : "block";
      if (sun) sun.style.display = isDark ? "block" : "none";
      if (btn) {
        btn.title = isDark ? "Passer en mode clair" : "Passer en mode sombre";
        btn.setAttribute("aria-label", isDark ? "Passer en mode clair" : "Passer en mode sombre");
      }
      const metaTheme = document.getElementById("meta-theme-color");
      if (metaTheme) metaTheme.setAttribute("content", isDark ? "#0B1120" : "#F8FAFC");
    }

    function toggleDarkMode() {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (isDark) {
        document.documentElement.removeAttribute("data-theme");
        try { localStorage.setItem(STORAGE_THEME_KEY, "light"); } catch (_) {}
      } else {
        document.documentElement.setAttribute("data-theme", "dark");
        try { localStorage.setItem(STORAGE_THEME_KEY, "dark"); } catch (_) {}
      }
      syncThemeButtonIcon();
    }

/*__BLOC_CHECKLIST_JS__*/
    function switchTab(tab) {
      if (tab === "avis") tab = "avis-interv";
      currentTab = tab;
      ["agenda", "activite", "avis-interv", "avis-diag", "perso", "suivi", "bloc", "patients", "annuaire"].forEach(t => {
        const sec = document.getElementById("tab-" + t);
        const nav = document.getElementById("nav-" + t);
        if (sec) sec.style.display = t === tab ? "block" : "none";
        if (nav) nav.classList.toggle("active", t === tab);
      });
      updateBottomKpiActiveState();
      renderCurrentTab();
      if (tab === "annuaire") syncLiveAnnuaireJson();
    }

    function renderCurrentTab() {
      updateBottomKpiActiveState();
      if (currentTab === "agenda") renderCalendar();
      else if (currentTab === "activite") renderActiviteTab();
      else if (currentTab === "avis-interv" || currentTab === "avis-diag") renderAvisTab();
      else if (currentTab === "perso") renderPersoTab();
      else if (currentTab === "suivi") renderSuiviTab();
      else if (currentTab === "patients") renderPatientsTab();
      else if (currentTab === "annuaire") renderAnnuaireTab();
      else if (currentTab === "bloc") renderBlocTab();
    }

    window.addEventListener("DOMContentLoaded", () => {
      syncThemeButtonIcon();
      if ("serviceWorker" in navigator) {
        navigator.serviceWorker.register("./sw.js").then(reg => {
          if (reg) reg.update().catch(() => {});
        }).catch(() => {});
      }
      // Si une nouvelle version est publiée alors que l'écran de verrouillage est affiché, purger le cache SW et recharger
      fetch("./index.html?_t=" + Date.now(), { cache: "no-store" })
        .then(r => r.ok ? r.text() : null)
        .then(async htmlTxt => {
          if (!htmlTxt) return;
          const buildMatch = htmlTxt.match(/\/\*__APP_BUILD_ID:(v\d+)__\*\//);
          // Version de la page en cours lue dans son propre marqueur (jamais de valeur codée en dur → pas de boucle de rechargement)
          const selfMatch = document.documentElement.innerHTML.match(/\/\*__APP_BUILD_ID:(v\d+)__\*\//);
          const selfBuild = selfMatch ? selfMatch[1] : null;
          const lastReload = Number(sessionStorage.getItem("cochin_build_reload_at") || 0);
          if (buildMatch && buildMatch[1] && selfBuild && buildMatch[1] !== selfBuild && Date.now() - lastReload > 60000) {
            sessionStorage.setItem("cochin_build_reload_at", String(Date.now()));
            if ("caches" in window) {
              try {
                const keys = await caches.keys();
                await Promise.all(keys.map(k => caches.delete(k)));
              } catch (_) {}
            }
            window.location.reload();
          }
        })
        .catch(() => {});
      initPullToRefresh();
      loadSuiviBlocMap(null);
      syncLiveAnnuaireJson();
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") {
          rollSelectedDateIfNewDay();
          syncLiveAnnuaireJson();
          if (localStorage.getItem(STORAGE_PIN_KEY)) {
            syncFromCloud(false);
          }
        }
      });
      appData.Questions_perso = loadPersoWithLocalStatus(null);
      appData.Demandes_avis = applyLocalAvisStatus(appData.Demandes_avis);
      updateKpis();
      renderCurrentTab();
      const savedPin = localStorage.getItem(STORAGE_PIN_KEY);
      const cached = localStorage.getItem(STORAGE_CACHE_KEY);
      if (savedPin) {
        document.getElementById("lock-screen").classList.add("hidden");
        if (cached) {
          try {
            const parsed = JSON.parse(cached);
            if (parsed.data) applySheetData(parsed.data, parsed.synced_at);
          } catch (e) {}
        }
        syncFromCloud(false);
      }
    });
  </script>
</body>
</html>
"""

html_out = (
    html_template
    .replace("__GARDES_JSON__", js_json(gardes_dict))
    .replace("__GENERAL_PLANNING_JSON__", js_json(general_planning))
    .replace("__CONGES_JSON__", js_json(conges_data.get("conges", [])))
    .replace("__FERMETURES_JSON__", js_json(conges_data.get("fermetures", [])))
    .replace("__MY_PLANNING_AUTO_JSON__", js_json(my_planning_auto))
    .replace("__INTERNES_BY_DAY_JSON__", js_json(internes_by_day))
    .replace("__ANNUAIRE_JSON__", js_json(cochin_phone_directory))
    .replace("__INITIAL_SHEET_DATA_JSON__", "{}")
    .replace("/*__BLOC_CHECKLIST_JS__*/", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloc_checklist.js"), encoding="utf-8").read())
    .replace("/*__BLOC_CHECKLIST_CSS__*/", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloc_checklist.css"), encoding="utf-8").read())
)

assert_no_sensitive_data(html_out)

import subprocess, tempfile
for _idx, _scr in enumerate(re.findall(r"<script[^>]*>(.*?)</script>", html_out, re.S)):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as _tf:
        _tf.write(_scr)
        _tpath = _tf.name
    _chk = subprocess.run(["node", "--check", _tpath], capture_output=True, text=True)
    if _chk.returncode != 0:
        raise RuntimeError(f"JS syntax error in script block {_idx}:\n{_chk.stderr}")

with open("/Users/thomaslefevre/Documents/Agendainterventionnel/index.html", "w") as f:
    f.write(html_out)

print("Generated coherent index.html successfully! Size:", len(html_out))
