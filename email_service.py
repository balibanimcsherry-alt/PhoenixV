import smtplib, ssl as _ssl, logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from config import settings

log = logging.getLogger(__name__)

# ── Unsplash beach/Gulf images (reliable CDN) ────────────────────────────────
IMG_HERO_TEAL    = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=640&h=380&fit=crop&q=85'
IMG_HERO_SUNSET  = 'https://images.unsplash.com/photo-1476673160081-cf065607f449?w=640&h=380&fit=crop&q=85'
IMG_HERO_ARRIVAL = 'https://images.unsplash.com/photo-1544551763-46a013bb70d5?w=640&h=380&fit=crop&q=85'
IMG_HERO_REVIEW  = 'https://images.unsplash.com/photo-1499793983690-e29da59ef1c2?w=640&h=380&fit=crop&q=85'
IMG_WAVE_BG      = 'https://images.unsplash.com/photo-1505118380757-91f5f5632de0?w=640&h=120&fit=crop&q=60'

PROPERTY_NAME = 'Coastal Haven at Phoenix V'
PROPERTY_ADDR = '24400 Perdido Beach Blvd, Orange Beach, AL 36561'
PROPERTY_URL  = 'https://orangebeachstay.com'
SUPPORT_EMAIL = settings.from_email or settings.smtp_user or 'info@orangebeachstay.com'

# Deep ocean palette
_C_OCEAN   = '#004f62'   # deep Gulf water — footer, strong text
_C_TEAL    = '#006e8a'   # tropical teal — primary brand
_C_SEA     = '#00a8c8'   # bright aqua — links, accents
_C_SEAFOAM = '#5dd9ea'   # light seafoam — highlights
_C_SAND    = '#f0a020'   # golden sand — warm accent
_C_CORAL   = '#ff6e4a'   # beach coral / sunset
_C_PEARL   = '#fffdf6'   # warm sandy cream — backgrounds

# ── Shared CSS ───────────────────────────────────────────────────────────────
_CSS = f"""
body,table,td,p,a,li{{-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%}}
table,td{{mso-table-lspace:0;mso-table-rspace:0}}
img{{-ms-interpolation-mode:bicubic;border:0;height:auto;line-height:100%;outline:none;text-decoration:none}}
body{{margin:0;padding:0;background:#d4f1f9;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%}}
.outer{{width:100%!important;background:linear-gradient(175deg,#d4f1f9 0%,#fffdf5 48%,#fff8e4 100%)}}
.shell{{max-width:760px;margin:0 auto;background:#ffffff;border-radius:22px;overflow:hidden;
  box-shadow:0 12px 64px rgba(7,45,58,.18),0 2px 12px rgba(7,45,58,.08)}}
/* TOP STRIPE — brand colours */
.top-stripe{{height:6px;background:linear-gradient(90deg,{_C_CORAL} 0%,{_C_SAND} 22%,{_C_SEA} 45%,{_C_SEAFOAM} 65%,{_C_SEA} 80%,{_C_CORAL} 100%)}}
/* Hero */
.hero-img{{width:100%;display:block;max-height:360px;object-fit:cover}}
.hero-overlay{{margin-top:-8px}}
.hero-text{{padding:0 44px 42px;color:#fff;position:relative}}
.hero-eyebrow{{font-size:10px;letter-spacing:3px;font-weight:800;text-transform:uppercase;
  opacity:.82;margin-bottom:10px;color:{_C_SEAFOAM}}}
.hero-title{{font-family:Georgia,'Times New Roman',serif;font-size:34px;font-weight:700;
  line-height:1.15;margin:0;text-shadow:0 3px 18px rgba(0,0,0,.45)}}
.hero-sub{{font-size:14px;opacity:.85;margin:10px 0 0;font-style:italic}}
/* Body */
.body{{padding:42px 44px}}
.greeting{{font-size:16px;line-height:1.8;color:#1a3840;margin:0 0 28px;
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}
/* Ref box */
.ref-box{{background:linear-gradient(135deg,#fff8e4,#ffefc8);border:1px solid #f5d888;
  border-radius:14px;padding:20px 28px;text-align:center;margin:0 0 30px;
  box-shadow:inset 0 1px 4px rgba(240,160,32,.08)}}
.ref-label{{font-size:10px;font-weight:800;letter-spacing:2px;text-transform:uppercase;color:{_C_SEA};margin-bottom:8px}}
.ref-number{{font-family:Georgia,serif;font-size:27px;font-weight:700;color:{_C_TEAL};letter-spacing:1.5px}}
/* Date band */
.date-band{{border-radius:14px;overflow:hidden;border:1px solid #b8dfe8;margin:0 0 30px}}
.date-cell{{padding:22px 28px;text-align:center;
  background:linear-gradient(160deg,#dff6fa,#fffdf6)}}
.date-divider{{width:1px;background:linear-gradient(180deg,transparent,#a8d4dc,transparent)}}
.date-label{{font-size:9px;font-weight:900;letter-spacing:2.5px;text-transform:uppercase;color:{_C_SEA};margin-bottom:8px}}
.date-value{{font-family:Georgia,serif;font-size:17px;font-weight:700;color:{_C_OCEAN};line-height:1.3}}
.date-note{{font-size:12px;color:#7aabb4;margin-top:5px;font-style:italic}}
/* Detail rows */
.detail-table{{width:100%;border-radius:14px;overflow:hidden;border:1px solid #d0eaee;
  margin:0 0 30px;border-collapse:collapse}}
.detail-row td{{padding:13px 22px;font-size:14px;border-bottom:1px solid #e4f2f5;
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}
.detail-row:last-child td{{border-bottom:none}}
.detail-row td:first-child{{color:#6a9eaa;white-space:nowrap;width:38%;font-weight:500}}
.detail-row td:last-child{{font-weight:600;color:{_C_OCEAN}}}
.detail-total td{{background:linear-gradient(135deg,#dff6fa,#c8eef5);border-bottom:none!important}}
.detail-total td:first-child{{font-weight:700;color:{_C_TEAL}}}
.detail-total td:last-child{{font-size:21px;font-weight:800;color:{_C_TEAL}}}
/* Info boxes */
.info-box{{border-radius:14px;padding:24px 28px;margin:0 0 26px}}
.info-box-teal{{background:linear-gradient(135deg,#dff7fa,#c4eef5);border-left:4px solid {_C_SEA}}}
.info-box-sand{{background:linear-gradient(135deg,#fff6dc,#ffeab8);border-left:4px solid {_C_SAND}}}
.info-box-green{{background:linear-gradient(135deg,#eaf7ef,#d8f0e4);border-left:4px solid #2a9d5c}}
.info-box h3{{font-size:11px;font-weight:800;color:{_C_TEAL};margin:0 0 14px;
  text-transform:uppercase;letter-spacing:1.2px}}
.info-box-sand h3{{color:#8a5e00}}
.info-box-green h3{{color:#1a6630}}
.info-box ul{{margin:0;padding-left:18px}}
.info-box li{{font-size:14px;color:#234047;line-height:2.1;padding-left:2px;
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}
/* Stats */
.stat-cell{{text-align:center;padding:22px 12px;
  background:linear-gradient(160deg,#dff7fc,#fffdf5);border-radius:12px;
  border:1px solid #a8e4f0}}
.stat-value{{font-family:Georgia,serif;font-size:30px;font-weight:700;color:{_C_TEAL};line-height:1}}
.stat-label{{font-size:10px;color:#7aabb4;text-transform:uppercase;letter-spacing:1.2px;margin-top:6px}}
/* CTA */
.cta{{text-align:center;margin:32px 0 10px}}
.cta-btn{{display:inline-block;
  background:linear-gradient(135deg,{_C_CORAL} 0%,{_C_SAND} 100%);
  color:#ffffff!important;text-decoration:none;padding:18px 52px;
  border-radius:999px;font-size:15px;font-weight:700;letter-spacing:.5px;
  box-shadow:0 8px 28px rgba(255,110,74,.38),0 2px 6px rgba(255,110,74,.18)}}
/* Wave accent */
.wave-div{{height:7px;background:linear-gradient(90deg,
  {_C_CORAL} 0%,{_C_SAND} 20%,{_C_SEA} 42%,{_C_SEAFOAM} 58%,{_C_SEA} 78%,{_C_CORAL} 100%)}}
/* Wave-bg content band */
.wave-bg{{background-color:#edf8fa;background-image:url('{IMG_WAVE_BG}');
  background-size:cover;background-position:center;background-repeat:no-repeat}}
.wave-bg-inner{{background:rgba(238,248,250,.94);padding:28px 36px}}
/* Footer */
.footer{{background:linear-gradient(160deg,#005f72 0%,#007a90 60%,#005f72 100%);padding:34px 44px;text-align:center}}
.footer-logo{{font-family:Georgia,serif;font-size:19px;font-weight:700;
  color:{_C_SAND};margin:0 0 10px;letter-spacing:.5px}}
.footer-tagline{{font-size:12px;color:{_C_SEAFOAM};margin:0 0 16px;font-style:italic;opacity:.88}}
.footer-addr{{font-size:12px;color:#a8dce8;line-height:2;margin:0 0 16px}}
.footer-links{{margin:0 0 16px}}
.footer-links a{{color:{_C_SEAFOAM};font-size:12px;text-decoration:none;margin:0 10px;opacity:.92}}
.footer-links a:hover{{opacity:1}}
.footer-divider{{height:1px;background:linear-gradient(90deg,transparent,{_C_SEAFOAM},transparent);margin:0 0 14px}}
.footer-legal{{font-size:11px;color:#8cc8d8;line-height:1.6}}
@media only screen and (max-width:600px){{
  .shell{{border-radius:0!important}}
  .outer-td{{padding:0!important}}
  .body{{padding:24px 18px!important}}
  .hero-text{{padding:0 18px 24px!important}}
  .hero-title{{font-size:24px!important}}
  .footer{{padding:24px 18px!important}}
  .date-cell{{padding:14px!important}}
  .wave-bg-inner{{padding:18px!important}}
  .ref-box{{padding:14px 16px!important}}
  .cta-btn{{padding:15px 32px!important;font-size:14px!important}}
}}
"""

def _shell(hero_img: str, hero_gradient: str, eyebrow: str, title: str, subtitle: str, body_html: str) -> str:
    year = datetime.now().year
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<title>{title}</title>
<style>{_CSS}</style>
</head>
<body>
<table class="outer" width="100%" cellpadding="0" cellspacing="0" role="presentation" style="background:linear-gradient(175deg,#d4f1f9 0%,#fffdf5 48%,#fff8e4 100%)">
<tr><td class="outer-td" align="center" style="padding:40px 20px 56px">
<table class="shell" width="760" cellpadding="0" cellspacing="0" role="presentation" style="max-width:760px;width:100%">

  <!-- TOP BRAND STRIPE -->
  <tr><td class="top-stripe" style="padding:0;font-size:0;line-height:0">&nbsp;</td></tr>

  <!-- HERO IMAGE -->
  <tr><td style="padding:0;font-size:0;line-height:0">
    <img class="hero-img" src="{hero_img}" alt="Coastal Haven — Orange Beach, AL" width="760" style="width:100%;display:block;max-height:380px;object-fit:cover">
  </td></tr>

  <!-- HERO TEXT OVER GRADIENT -->
  <tr><td class="hero-overlay" style="background:{hero_gradient};padding:0">
    <table width="100%" cellpadding="0" cellspacing="0">
      <tr><td class="hero-text">
        <div class="hero-eyebrow">&#9670; Coastal Haven &nbsp;·&nbsp; Orange Beach, AL</div>
        <div class="hero-title">{title}</div>
        <div class="hero-sub">{subtitle}</div>
      </td></tr>
    </table>
  </td></tr>

  <!-- WAVE ACCENT -->
  <tr><td class="wave-div" style="font-size:0;line-height:0">&nbsp;</td></tr>

  <!-- BODY -->
  <tr><td class="body">{body_html}</td></tr>

  <!-- FOOTER -->
  <tr><td class="footer">
    <div class="footer-logo">&#127754; {PROPERTY_NAME}</div>
    <div class="footer-tagline">Gulf-front luxury on Alabama's white-sand coast</div>
    <div class="footer-addr">
      {PROPERTY_ADDR}<br>
      14th Floor &nbsp;·&nbsp; Gulf of Mexico Front &nbsp;·&nbsp; Private Beach Access
    </div>
    <div class="footer-divider"></div>
    <div class="footer-links">
      <a href="{PROPERTY_URL}">Book Direct &amp; Save</a>
      &nbsp;·&nbsp;
      <a href="{PROPERTY_URL}/contact">Contact Host</a>
      &nbsp;·&nbsp;
      <a href="{PROPERTY_URL}/#faq">FAQs</a>
    </div>
    <div class="footer-legal">
      &copy; {year} Coastal Haven. This is a transactional email regarding your reservation.<br>
      You are receiving this because you booked or inquired at {PROPERTY_URL}
    </div>
  </td></tr>

</table>
</td></tr>
</table>
</body>
</html>"""

# ── Transport ────────────────────────────────────────────────────────────────
def _send(to_email: str, subject: str, html: str, text: str = '') -> bool:
    if not settings.smtp_user or not settings.smtp_password:
        log.warning('SMTP not configured — skipping email to %s', to_email)
        return False
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        from_addr = settings.noreply_email or settings.from_email or settings.smtp_user
        msg['From'] = f'{settings.from_name} <{from_addr}>'
        msg['To'] = to_email
        if text:
            msg.attach(MIMEText(text, 'plain'))
        msg.attach(MIMEText(html, 'html'))
        if settings.smtp_port == 465:
            _ctx = _ssl.create_default_context()
            _ctx.check_hostname = False
            _ctx.verify_mode = _ssl.CERT_NONE
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=_ctx) as s:
                s.login(settings.smtp_user, settings.smtp_password)
                s.sendmail(settings.smtp_user, to_email, msg.as_string())
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as s:
                s.ehlo(); s.starttls()
                s.login(settings.smtp_user, settings.smtp_password)
                s.sendmail(settings.smtp_user, to_email, msg.as_string())
        log.info('Email sent to %s: %s', to_email, subject)
        return True
    except Exception as e:
        log.error('Email failed to %s: %s', to_email, e)
        return False

def _fmt(d: str) -> str:
    for fmt in ('%Y-%m-%d',):
        try:
            return datetime.strptime(d, fmt).strftime('%A, %B %-d, %Y')
        except:
            try: return datetime.strptime(d, fmt).strftime('%A, %B %d, %Y')
            except: pass
    return d

# ════════════════════════════════════════════════════════════════════════════
# TEMPLATE 1 — BOOKING CONFIRMATION
# ════════════════════════════════════════════════════════════════════════════
def send_booking_confirmation(booking: dict) -> bool:
    to = booking.get('email', '')
    if not to: return False
    from datetime import date as _date
    try:
        nights = (_date.fromisoformat(booking['checkout']) - _date.fromisoformat(booking['checkin'])).days
    except: nights = 0
    ref   = f"#CHV-{str(booking['id']).zfill(4)}"
    name  = booking.get('guest_name') or 'Guest'
    first = name.split()[0]
    ci    = _fmt(booking['checkin'])
    co    = _fmt(booking['checkout'])
    total = f"${booking['total']:.2f}"
    guests = booking.get('guests', 1)

    body = f"""
<p class="greeting">
  Dear {first},<br><br>
  Your reservation at <strong>{PROPERTY_NAME}</strong> is <strong>confirmed</strong>
  and payment has been securely processed. We are thrilled to host you on
  Alabama's beautiful Gulf Coast!
</p>

<!-- Booking reference -->
<div class="ref-box">
  <div class="ref-label">Booking Confirmation Number</div>
  <div class="ref-number">{ref}</div>
  <div style="font-size:12px;color:#6a9eaa;margin-top:6px">Keep this number for your records</div>
</div>

<!-- Date band -->
<table class="date-band" width="100%" cellpadding="0" cellspacing="0">
<tr>
  <td class="date-cell" width="43%">
    <div class="date-label">&#9658; Check-in</div>
    <div class="date-value">{ci}</div>
    <div class="date-note">After 4:00 PM</div>
  </td>
  <td class="date-divider" width="1"></td>
  <td style="text-align:center;padding:16px 8px;background:#e4f5f8;width:14%">
    <div style="font-family:Georgia,serif;font-size:26px;font-weight:700;color:{_C_TEAL};line-height:1">{nights}</div>
    <div style="font-size:9px;font-weight:800;letter-spacing:1.5px;text-transform:uppercase;color:#7aabb4;margin-top:4px">nights</div>
  </td>
  <td class="date-divider" width="1"></td>
  <td class="date-cell" width="43%">
    <div class="date-label">&#9658; Check-out</div>
    <div class="date-value">{co}</div>
    <div class="date-note">By 10:00 AM</div>
  </td>
</tr>
</table>

<!-- Booking details -->
<table class="detail-table" width="100%" cellpadding="0" cellspacing="0">
<tr class="detail-row"><td>Property</td><td><strong>{PROPERTY_NAME}</strong></td></tr>
<tr class="detail-row"><td>Unit</td><td>Unit 1408 &nbsp;&middot;&nbsp; 14th Floor &nbsp;&middot;&nbsp; Gulf Front</td></tr>
<tr class="detail-row"><td>Address</td><td>{PROPERTY_ADDR}</td></tr>
<tr class="detail-row"><td>Guest</td><td>{name}</td></tr>
<tr class="detail-row"><td>Guests</td><td>{guests} guest{"s" if guests != 1 else ""}</td></tr>
<tr class="detail-row"><td>Duration</td><td>{nights} night{"s" if nights != 1 else ""}</td></tr>
<tr class="detail-row detail-total"><td>Total Charged</td><td>{total}</td></tr>
</table>

<!-- What happens next — wave bg -->
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;border-radius:14px;overflow:hidden;border:1px solid #b8dfe8">
<tr><td class="wave-bg"><div class="wave-bg-inner">
  <div class="info-box info-box-teal" style="margin:0">
    <h3>&#128203; What happens next</h3>
    <ul>
      <li><strong>48 hours before arrival</strong> — door code, WiFi details &amp; full check-in instructions emailed to you</li>
      <li><strong>Day of arrival</strong> — check in any time after <strong>4:00 PM</strong></li>
      <li><strong>Parking</strong> — covered garage included, no reservation needed, elevator to 14th floor</li>
      <li><strong>Amenities</strong> — heated pool &amp; hot tub open 7 AM–10 PM; private Gulf beach access via east boardwalk</li>
      <li><strong>Kitchen</strong> — fully equipped with starter supplies for your first night</li>
    </ul>
  </div>
</div></td></tr>
</table>

<!-- Property highlights -->
<div class="info-box info-box-sand">
  <h3>&#127956; Property highlights</h3>
  <ul>
    <li>Panoramic Gulf of Mexico views from your private 14th-floor balcony</li>
    <li>4 bedrooms &nbsp;·&nbsp; 4 bathrooms &nbsp;·&nbsp; sleeps up to 10</li>
    <li>Beach chairs, umbrellas &amp; boogie boards provided</li>
    <li>Smart TV, high-speed WiFi throughout &amp; full entertainment setup</li>
    <li>Steps from Gulf State Park, restaurants &amp; watersports rentals</li>
  </ul>
</div>

<!-- Cancellation policy -->
<div class="info-box info-box-green">
  <h3>&#10004; Cancellation &amp; refund policy</h3>
  <ul>
    <li><strong>30+ days before check-in</strong> — full refund</li>
    <li><strong>14–30 days before check-in</strong> — 50% refund</li>
    <li><strong>Within 14 days</strong> — non-refundable</li>
  </ul>
</div>

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}">Visit Our Website</a>
</div>
<p style="text-align:center;font-size:13px;color:#7aabb0;margin-top:18px;line-height:1.7">
  Questions before your trip? We're happy to help.<br>
  Reply to this email or contact us at <a href="mailto:{SUPPORT_EMAIL}" style="color:{_C_SEA};font-weight:600">{SUPPORT_EMAIL}</a>
</p>"""

    html = _shell(IMG_HERO_TEAL,
        f'linear-gradient(160deg,rgba(5,30,40,.12) 0%,{_C_OCEAN}cc 100%)',
        'Booking Confirmed &#10003;', 'Your Gulf Coast escape is officially booked!',
        f'{nights} nights &nbsp;&middot;&nbsp; {booking["checkin"]} &#8594; {booking["checkout"]}', body)

    text = f"""Booking Confirmed — {ref}

Hi {first}, your reservation at {PROPERTY_NAME} is confirmed.

Confirmation: {ref}
Property:     {PROPERTY_NAME}, Unit 1408, 14th Floor
Address:      {PROPERTY_ADDR}
Check-in:     {ci} — after 4:00 PM
Check-out:    {co} — by 10:00 AM
Nights:       {nights}
Guests:       {guests}
Total:        {total}

Door code & WiFi details will be emailed 48h before arrival.
Questions? {SUPPORT_EMAIL}"""

    return _send(to, f'Booking Confirmed {ref} — {PROPERTY_NAME}', html, text)


# ════════════════════════════════════════════════════════════════════════════
# TEMPLATE 2 — PRE-ARRIVAL (48h before check-in)
# ════════════════════════════════════════════════════════════════════════════
def send_pre_arrival(booking: dict, door_code: str = '', wifi_name: str = '', wifi_pass: str = '') -> bool:
    to = booking.get('email', '')
    if not to: return False
    name  = booking.get('guest_name') or 'Guest'
    first = name.split()[0]
    ci    = _fmt(booking['checkin'])
    ref   = f"#CHV-{str(booking['id']).zfill(4)}"

    door_section = f"""
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;border-radius:12px;overflow:hidden;border:1px solid #b0dce4">
<tr><td class="wave-bg"><div class="wave-bg-inner">
  <table width="100%" cellpadding="0" cellspacing="0">
  <tr>
    <td style="width:33%;text-align:center;padding:18px 10px;background:rgba(13,95,107,.08);border-radius:10px">
      <div style="font-size:26px;margin-bottom:6px">🔑</div>
      <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5a8a90;margin-bottom:4px">Door Code</div>
      <div style="font-family:Georgia,serif;font-size:22px;font-weight:700;color:#0d5f6b;letter-spacing:3px">{door_code or '—'}</div>
    </td>
    <td width="12"></td>
    <td style="width:33%;text-align:center;padding:18px 10px;background:rgba(13,95,107,.08);border-radius:10px">
      <div style="font-size:26px;margin-bottom:6px">📶</div>
      <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5a8a90;margin-bottom:4px">WiFi Network</div>
      <div style="font-family:Georgia,serif;font-size:16px;font-weight:700;color:#0d5f6b">{wifi_name or '—'}</div>
    </td>
    <td width="12"></td>
    <td style="width:33%;text-align:center;padding:18px 10px;background:rgba(13,95,107,.08);border-radius:10px">
      <div style="font-size:26px;margin-bottom:6px">🔐</div>
      <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5a8a90;margin-bottom:4px">WiFi Password</div>
      <div style="font-family:Georgia,serif;font-size:16px;font-weight:700;color:#0d5f6b">{wifi_pass or '—'}</div>
    </td>
  </tr>
  </table>
</div></td></tr>
</table>""" if door_code or wifi_name else ''

    body = f"""
<p class="greeting">Hi {first}, your Gulf Coast escape is <strong>tomorrow!</strong> 🌊<br>
Here are everything you need to walk right in and start relaxing.</p>

<div class="ref-box">
  <div class="ref-label">Your reservation</div>
  <div class="ref-number">{ref} · {ci}</div>
</div>

{door_section}

<div class="info-box info-box-teal">
  <h3>🏠 Check-in steps</h3>
  <ul>
    <li>Check-in is after <strong>4:00 PM</strong></li>
    <li>Park in the covered garage — look for the reserved spot marked 1408</li>
    <li>Take the elevator to the <strong>14th floor</strong>, unit <strong>1408</strong></li>
    <li>Enter your door code on the keypad — no physical key needed</li>
    <li>The welcome binder on the kitchen counter has everything you need</li>
  </ul>
</div>

<div class="info-box info-box-sand">
  <h3>🌅 What to expect at the property</h3>
  <ul>
    <li>Gulf-front balcony with panoramic ocean views — best sunrise spot on the coast</li>
    <li>Heated pool &amp; hot tub open 7 AM – 10 PM</li>
    <li>Private beach access via the boardwalk at the east end of the building</li>
    <li>Beach chairs &amp; umbrella in the unit's storage closet</li>
    <li>Full kitchen with starter supplies (coffee, paper towels, trash bags)</li>
  </ul>
</div>

<div class="info-box info-box-green">
  <h3>📞 Emergency contacts</h3>
  <ul>
    <li>Owner/Host: <a href="mailto:{SUPPORT_EMAIL}" style="color:#1a6630">{SUPPORT_EMAIL}</a></li>
    <li>Building security: Available at the front desk 24/7</li>
    <li>Maintenance urgent: Reply to this email</li>
  </ul>
</div>

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}">View Full Property Guide</a>
</div>
<p style="text-align:center;font-size:13px;color:#7aabb0;margin-top:16px">
  Safe travels! We're excited to have you. Any questions — just reply to this email.
</p>"""

    html = _shell(IMG_HERO_ARRIVAL,
        'linear-gradient(180deg,rgba(5,20,50,.10) 0%,rgba(5,35,80,.68) 100%)',
        "You're Almost Here!", 'Check-in details for your Gulf Coast stay',
        f'Arriving tomorrow · {ci} · Unit 1408', body)

    text = f"""See you tomorrow! — {ref}
Hi {first}, your check-in is tomorrow ({ci}).
Door code: {door_code or 'see welcome email'}
WiFi: {wifi_name or '—'} / {wifi_pass or '—'}
Check-in after 4 PM, 14th floor unit 1408. Questions? {SUPPORT_EMAIL}"""

    return _send(to, f"You're checking in tomorrow — {PROPERTY_NAME}", html, text)


# ════════════════════════════════════════════════════════════════════════════
# TEMPLATE 3 — CHECKOUT REMINDER (day before checkout)
# ════════════════════════════════════════════════════════════════════════════
def send_checkout_reminder(booking: dict) -> bool:
    to = booking.get('email', '')
    if not to: return False
    name  = booking.get('guest_name') or 'Guest'
    first = name.split()[0]
    co    = _fmt(booking['checkout'])
    ref   = f"#CHV-{str(booking['id']).zfill(4)}"

    body = f"""
<p class="greeting">Hi {first}, hope you've had an incredible time on the Gulf! 🌊<br>
Just a friendly reminder that check-out is <strong>tomorrow by 10:00 AM</strong>.</p>

<div class="ref-box">
  <div class="ref-label">Check-out</div>
  <div class="ref-number">{co} · By 10:00 AM</div>
</div>

<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;border-radius:12px;overflow:hidden;border:1px solid #b0dce4">
<tr><td class="wave-bg"><div class="wave-bg-inner">
  <div class="info-box info-box-teal" style="margin:0">
    <h3>✅ Check-out checklist</h3>
    <ul>
      <li>Strip the beds &amp; leave linens in the laundry room</li>
      <li>Run the dishwasher with any dirty dishes</li>
      <li>Take out all trash to the hallway bin</li>
      <li>Return beach chairs &amp; umbrella to the storage closet</li>
      <li>Close &amp; lock all windows and the balcony door</li>
      <li>The door will lock automatically — no need to return a key</li>
    </ul>
  </div>
</div></td></tr>
</table>

<div class="info-box info-box-sand">
  <h3>🏖️ Squeeze in one last sunrise</h3>
  <ul>
    <li>Sunrise on the 14th-floor balcony is worth setting an early alarm</li>
    <li>The beach is at its most peaceful before 8 AM</li>
    <li>Perdido Pass is a short 10-min drive if you want a final dolphin-watch</li>
  </ul>
</div>

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}/#book">Book Your Next Stay</a>
</div>
<p style="text-align:center;font-size:13px;color:#7aabb0;margin-top:16px">
  Need a late checkout? Reply to this email and we'll do our best to accommodate you.
</p>"""

    html = _shell(IMG_HERO_SUNSET,
        'linear-gradient(180deg,rgba(80,30,5,.12) 0%,rgba(60,20,5,.65) 100%)',
        'Check-out Tomorrow', 'Thanks for staying with us — see you next time!',
        f'Check-out by 10:00 AM · {co}', body)

    text = f"""Check-out reminder — {ref}
Hi {first}, checkout is tomorrow ({co}) by 10:00 AM.
Checklist: strip beds, run dishwasher, take out trash, close windows, lock balcony door.
Need a late checkout? Email us at {SUPPORT_EMAIL}"""

    return _send(to, f'Check-out tomorrow by 10 AM — {PROPERTY_NAME}', html, text)


# ════════════════════════════════════════════════════════════════════════════
# TEMPLATE 4 — POST-STAY REVIEW REQUEST
# ════════════════════════════════════════════════════════════════════════════
def send_review_request(booking: dict) -> bool:
    to = booking.get('email', '')
    if not to: return False
    name  = booking.get('guest_name') or 'Guest'
    first = name.split()[0]
    ref   = f"#CHV-{str(booking['id']).zfill(4)}"

    body = f"""
<p class="greeting">Hi {first}, we hope your stay at <strong>{PROPERTY_NAME}</strong> left you feeling rested, salty-haired, and sun-kissed. 🌅<br><br>
If you have a moment, we'd love to hear about your experience.</p>

<!-- Review stats display -->
<table width="100%" cellpadding="0" cellspacing="0" class="stat-grid" style="margin:0 0 28px">
<tr>
  <td class="stat-cell" style="text-align:center;padding:20px 10px;background:#f0fafc;border-radius:10px">
    <div class="stat-value">4.96</div>
    <div class="stat-label">Avg Rating</div>
  </td>
  <td width="14"></td>
  <td class="stat-cell" style="text-align:center;padding:20px 10px;background:#f0fafc;border-radius:10px">
    <div class="stat-value" style="font-size:22px">★★★★★</div>
    <div class="stat-label">5-Star Reviews</div>
  </td>
  <td width="14"></td>
  <td class="stat-cell" style="text-align:center;padding:20px 10px;background:#f0fafc;border-radius:10px">
    <div class="stat-value">14th</div>
    <div class="stat-label">Floor Views</div>
  </td>
</tr>
</table>

<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 24px;border-radius:12px;overflow:hidden;border:1px solid #b0dce4">
<tr><td class="wave-bg"><div class="wave-bg-inner">
  <p style="font-size:14px;color:#2a4a4e;margin:0 0 16px;font-style:italic">
    "Reviews help future guests make informed decisions and help us keep making the experience better.
    Your honest feedback — whether 5 stars or suggestions — means everything to us."
  </p>
  <table width="100%" cellpadding="0" cellspacing="0">
  <tr>
    <td style="width:48%;text-align:center">
      <a href="https://www.airbnb.com/users/reviews" style="display:block;background:#FF5A5F;color:#fff;text-decoration:none;padding:13px 20px;border-radius:999px;font-weight:700;font-size:14px">
        ⭐ Review on Airbnb
      </a>
    </td>
    <td width="12"></td>
    <td style="width:48%;text-align:center">
      <a href="https://www.vrbo.com" style="display:block;background:#3D5A80;color:#fff;text-decoration:none;padding:13px 20px;border-radius:999px;font-weight:700;font-size:14px">
        ⭐ Review on VRBO
      </a>
    </td>
  </tr>
  </table>
</div></td></tr>
</table>

<div class="info-box info-box-teal">
  <h3>🔄 Already planning your next visit?</h3>
  <ul>
    <li>Book direct at <a href="{PROPERTY_URL}" style="color:#0d5f6b">{PROPERTY_URL}</a> and save <strong>10%</strong> vs OTAs</li>
    <li>Use code <strong>RETURN10</strong> for an extra 10% off as a returning guest</li>
    <li>Peak season books fast — lock in your dates before they go</li>
  </ul>
</div>

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}/#book">Book Your Return Stay →</a>
</div>

<p style="text-align:center;font-size:13px;color:#7aabb0;margin-top:16px">
  Something wasn't perfect? Please reach out directly at
  <a href="mailto:{SUPPORT_EMAIL}" style="color:#0d5f6b">{SUPPORT_EMAIL}</a> before leaving a review — we want to make it right.
</p>"""

    html = _shell(IMG_HERO_REVIEW,
        'linear-gradient(180deg,rgba(80,40,5,.10) 0%,rgba(50,20,5,.62) 100%)',
        'Thanks for Staying!', 'We hope the Gulf treated you well 🌊',
        f'Booking {ref} · We\'d love your review', body)

    text = f"""Thanks for staying with us — {ref}
Hi {first}, we hope you had an amazing time at {PROPERTY_NAME}!
If you have a moment, a review means the world to us.
Airbnb: https://www.airbnb.com/users/reviews
Coming back? Use code RETURN10 for 10% off at {PROPERTY_URL}
Any issues? Email us at {SUPPORT_EMAIL} before leaving a review."""

    return _send(to, f'How was your stay? — {PROPERTY_NAME}', html, text)


# ════════════════════════════════════════════════════════════════════════════
# OWNER NOTIFICATION (internal)
# ════════════════════════════════════════════════════════════════════════════
def send_owner_notification(booking: dict) -> bool:
    owner = settings.smtp_user
    if not owner: return False
    from datetime import date as _date
    try: nights = (_date.fromisoformat(booking['checkout']) - _date.fromisoformat(booking['checkin'])).days
    except: nights = 0
    ref = f"#CHV-{str(booking['id']).zfill(4)}"

    body = f"""
<p class="greeting">New direct booking just came in! 🎉</p>
<div class="ref-box">
  <div class="ref-label">Booking Reference</div>
  <div class="ref-number">{ref}</div>
</div>
<table class="detail-table" width="100%" cellpadding="0" cellspacing="0">
<tr class="detail-row"><td>Guest</td><td>{booking.get('guest_name','—')}</td></tr>
<tr class="detail-row"><td>Email</td><td><a href="mailto:{booking.get('email','')}" style="color:#0d5f6b">{booking.get('email','—')}</a></td></tr>
<tr class="detail-row"><td>Phone</td><td>{booking.get('phone','—')}</td></tr>
<tr class="detail-row"><td>Check-in</td><td>{booking['checkin']}</td></tr>
<tr class="detail-row"><td>Check-out</td><td>{booking['checkout']}</td></tr>
<tr class="detail-row"><td>Nights</td><td>{nights}</td></tr>
<tr class="detail-row"><td>Guests</td><td>{booking.get('guests','—')}</td></tr>
<tr class="detail-row detail-total"><td>Total</td><td>${booking['total']:.2f}</td></tr>
</table>
<p style="font-size:13px;color:#7aabb0;text-align:center">Paid via Stripe. Check your admin dashboard for full details.</p>"""

    html = _shell(IMG_HERO_TEAL,
        'linear-gradient(180deg,rgba(5,30,40,.15) 0%,rgba(5,50,60,.72) 100%)',
        f'New Booking {ref}', f'${booking["total"]:.0f} · {booking["checkin"]} → {booking["checkout"]}',
        f'{booking.get("guest_name","Guest")} · {nights} nights', body)

    return _send(owner, f'New booking {ref} — ${booking["total"]:.0f} — {booking["checkin"]}', html)


# ════════════════════════════════════════════════════════════════════════════
# OTA RESERVATION NOTIFICATION (owner — new iCal reservation found)
# ════════════════════════════════════════════════════════════════════════════
_PLATFORM_COLOR = {'airbnb': '#FF5A5F', 'vrbo': '#3D5A80', 'booking': '#003580'}
_PLATFORM_LABEL = {'airbnb': 'Airbnb', 'vrbo': 'VRBO', 'booking': 'Booking.com'}

def send_ota_reservation_notification(reservation: dict) -> bool:
    owner = settings.smtp_user
    if not owner: return False
    from datetime import date as _date
    platform = reservation.get('platform', 'ota')
    plabel   = _PLATFORM_LABEL.get(platform, platform.title())
    pcolor   = _PLATFORM_COLOR.get(platform, _C_TEAL)
    guest    = reservation.get('guest_name') or 'Guest'
    checkin  = reservation.get('checkin', '')
    checkout = reservation.get('checkout', '')
    phone    = reservation.get('phone', '') or reservation.get('guest_phone', '')
    email    = reservation.get('email', '') or reservation.get('guest_email', '')
    try:
        nights = (_date.fromisoformat(checkout) - _date.fromisoformat(checkin)).days
    except:
        nights = 0
    ci_fmt = _fmt(checkin)
    co_fmt = _fmt(checkout)

    contact_rows = ''
    if phone:
        contact_rows += f'<tr class="detail-row"><td>Phone</td><td><a href="tel:{phone}" style="color:{_C_SEA}">{phone}</a></td></tr>'
    if email:
        contact_rows += f'<tr class="detail-row"><td>Email</td><td><a href="mailto:{email}" style="color:{_C_SEA}">{email}</a></td></tr>'

    body = f"""
<p class="greeting">
  A new reservation via <strong style="color:{pcolor}">{plabel}</strong> was detected and saved. &#128197;
</p>

<!-- Platform badge -->
<div style="text-align:center;margin:0 0 28px">
  <span style="display:inline-block;background:{pcolor};color:#fff;
    padding:10px 28px;border-radius:999px;font-size:15px;font-weight:700;
    letter-spacing:.5px;box-shadow:0 4px 14px {pcolor}55">
    {plabel}
  </span>
</div>

<!-- Date band -->
<table class="date-band" width="100%" cellpadding="0" cellspacing="0">
<tr>
  <td class="date-cell" width="45%">
    <div class="date-label">Check-in</div>
    <div class="date-value">{ci_fmt}</div>
  </td>
  <td class="date-divider" width="1"></td>
  <td class="date-cell" width="10%" style="background:#e8f6f8">
    <div style="text-align:center;font-family:Georgia,serif;font-size:22px;
      font-weight:700;color:{_C_TEAL}">{nights}</div>
    <div style="font-size:10px;font-weight:800;letter-spacing:1px;
      text-transform:uppercase;color:#7aabb4;margin-top:4px">nights</div>
  </td>
  <td class="date-divider" width="1"></td>
  <td class="date-cell" width="45%">
    <div class="date-label">Check-out</div>
    <div class="date-value">{co_fmt}</div>
  </td>
</tr>
</table>

<!-- Guest details -->
<table class="detail-table" width="100%" cellpadding="0" cellspacing="0">
<tr class="detail-row"><td>Guest name</td><td><strong>{guest}</strong></td></tr>
{contact_rows}
<tr class="detail-row"><td>Nights</td><td>{nights} night{"s" if nights != 1 else ""}</td></tr>
<tr class="detail-row"><td>Source</td><td>{plabel} iCal sync</td></tr>
</table>

<div class="info-box info-box-teal">
  <h3>&#128203; Action checklist</h3>
  <ul>
    <li>Review dates in your {plabel} host dashboard</li>
    <li>Schedule cleaning for check-out day ({co_fmt})</li>
    <li>Send door code &amp; WiFi details 48 h before check-in</li>
    {'<li>Guest contact available above — reach out if needed</li>' if (phone or email) else '<li>No contact info extracted — use ' + plabel + ' host inbox</li>'}
  </ul>
</div>

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}/admin">Open Admin Dashboard</a>
</div>
<p style="text-align:center;font-size:12px;color:#8aacb4;margin-top:14px">
  Full guest messaging is available in the {plabel} host app.
</p>"""

    html = _shell(IMG_HERO_TEAL,
        f'linear-gradient(160deg,{pcolor}30 0%,{_C_OCEAN}cc 100%)',
        f'New {plabel} Reservation',
        f'{guest} &nbsp;·&nbsp; {checkin} &#8594; {checkout}',
        f'{nights} night{"s" if nights != 1 else ""} &nbsp;·&nbsp; synced from iCal',
        body)

    return _send(owner,
        f'New {plabel} reservation — {guest} · {checkin} ({nights}n)',
        html,
        f'New {plabel} reservation: {guest}, {checkin} → {checkout} ({nights} nights). View at {PROPERTY_URL}/admin')


# ════════════════════════════════════════════════════════════════════════════
# CARETAKER RESERVATION NOTIFICATION
# ════════════════════════════════════════════════════════════════════════════
IMG_HERO_CARETAKER = 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=640&h=380&fit=crop&q=85'

def send_caretaker_notification(reservation: dict, caretaker_email: str) -> bool:
    """Send a new-reservation alert to the caretaker with everything they need."""
    if not caretaker_email:
        return False
    from datetime import date as _date
    platform  = reservation.get('platform', 'direct')
    plabel    = _PLATFORM_LABEL.get(platform, platform.title() if platform else 'Direct')
    pcolor    = _PLATFORM_COLOR.get(platform, _C_TEAL)
    guest     = reservation.get('guest_name') or 'Guest name not shared'
    checkin   = reservation.get('checkin', '')
    checkout  = reservation.get('checkout', '')
    guests    = reservation.get('guests')
    try:
        nights = (_date.fromisoformat(checkout) - _date.fromisoformat(checkin)).days
    except:
        nights = 0
    ci_fmt = _fmt(checkin)
    co_fmt = _fmt(checkout)

    # Compute prep & clean dates
    try:
        clean_date = _fmt(checkout)
        prep_date  = _fmt((_date.fromisoformat(checkin) - __import__('datetime').timedelta(days=1)).isoformat())
    except:
        clean_date = co_fmt
        prep_date  = '1 day before check-in'

    guests_row = f'<tr class="detail-row"><td>Guests</td><td>{guests} guest{"s" if guests != 1 else ""}</td></tr>' if guests else ''

    # Google Calendar one-click links
    _gcal_base = 'https://www.google.com/calendar/render?action=TEMPLATE'
    _ci_compact = checkin.replace('-','') if checkin else ''
    _co_compact = checkout.replace('-','') if checkout else ''
    try:
        import datetime as _dt
        _clean_compact = (_dt.date.fromisoformat(checkout) + _dt.timedelta(days=1)).strftime('%Y%m%d')
        _next_clean_compact = _clean_compact
    except:
        _clean_compact = _co_compact
        _next_clean_compact = _co_compact
    _gcal_stay = (f"{_gcal_base}&text={guest.replace(' ','+')}+Stay+(Coastal+Haven)"
                  f"&dates={_ci_compact}/{_co_compact}"
                  f"&details=Guest+stay+at+Coastal+Haven+Unit+1408%2C+Phoenix+V%2C+Orange+Beach+AL"
                  f"&location=Phoenix+V+Unit+1408%2C+Orange+Beach%2C+AL")
    _gcal_clean = (f"{_gcal_base}&text=Clean+%26+Prep+Coastal+Haven+(checkout+{co_fmt})"
                   f"&dates={_co_compact}/{_next_clean_compact}"
                   f"&details=Guest+checkout+by+10+AM.+Clean+and+prep+unit+for+next+guest.+Coastal+Haven+Unit+1408%2C+Phoenix+V."
                   f"&location=Phoenix+V+Unit+1408%2C+Orange+Beach%2C+AL")

    body = f"""
<p class="greeting">
  A new reservation has been added to the calendar. Here's everything you need to prepare the unit.
</p>

<!-- Platform badge -->
<div style="text-align:center;margin:0 0 24px">
  <span style="display:inline-block;background:{pcolor};color:#fff;
    padding:9px 26px;border-radius:999px;font-size:14px;font-weight:700;
    letter-spacing:.5px;box-shadow:0 4px 14px {pcolor}55">
    {plabel} Reservation
  </span>
</div>

<!-- Date band -->
<table class="date-band" width="100%" cellpadding="0" cellspacing="0">
<tr>
  <td class="date-cell" width="43%">
    <div class="date-label">&#9658; Check-in</div>
    <div class="date-value">{ci_fmt}</div>
    <div class="date-note">Guests arrive after 4:00 PM</div>
  </td>
  <td class="date-divider" width="1"></td>
  <td style="text-align:center;padding:16px 8px;background:#e4f5f8;width:14%">
    <div style="font-family:Georgia,serif;font-size:26px;font-weight:700;color:{_C_TEAL};line-height:1">{nights}</div>
    <div style="font-size:9px;font-weight:800;letter-spacing:1.5px;text-transform:uppercase;color:#7aabb4;margin-top:4px">nights</div>
  </td>
  <td class="date-divider" width="1"></td>
  <td class="date-cell" width="43%">
    <div class="date-label">&#9658; Check-out</div>
    <div class="date-value">{co_fmt}</div>
    <div class="date-note">Guests leave by 10:00 AM</div>
  </td>
</tr>
</table>

<!-- Reservation details -->
<table class="detail-table" width="100%" cellpadding="0" cellspacing="0">
<tr class="detail-row"><td>Platform</td><td><strong>{plabel}</strong></td></tr>
<tr class="detail-row"><td>Guest name</td><td><strong>{guest}</strong></td></tr>
{guests_row}
<tr class="detail-row"><td>Stay duration</td><td>{nights} night{"s" if nights != 1 else ""}</td></tr>
<tr class="detail-row"><td>Unit</td><td>Coastal Haven · Phoenix V Unit 1408 · 14th Floor</td></tr>
</table>

<!-- Action checklist -->
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 26px;border-radius:14px;overflow:hidden;border:1px solid #b8dfe8">
<tr><td class="wave-bg"><div class="wave-bg-inner">
  <div class="info-box info-box-teal" style="margin:0">
    <h3>&#128203; Your action checklist</h3>
    <ul>
      <li><strong>Clean by 3:00 PM on {clean_date}</strong> — guests check out at 10 AM, next arrival at 4 PM</li>
      <li><strong>Day before check-in ({prep_date})</strong> — stock welcome supplies and verify door code works</li>
      <li>Strip all beds and replace with fresh linens</li>
      <li>Restock paper towels, trash bags, dish soap, and coffee pods</li>
      <li>Wipe all surfaces, clean bathrooms, mop floors</li>
      <li>Return beach chairs &amp; umbrella to storage closet</li>
      <li>Confirm balcony is swept and patio furniture is in order</li>
      <li>Run dishwasher and empty it before guests arrive</li>
    </ul>
  </div>
</div></td></tr>
</table>

<!-- Prep reminder -->
<div class="info-box info-box-sand">
  <h3>&#127968; Pre-arrival prep (day before check-in)</h3>
  <ul>
    <li>Test door keypad code is working</li>
    <li>Verify AC/heat is set to 72°F</li>
    <li>Place welcome binder on kitchen counter</li>
    <li>Check pool towels are stocked in the closet</li>
    <li>Ensure all TVs and WiFi are working</li>
    <li>Top off coffee, tea, and starter kitchen supplies</li>
  </ul>
</div>

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}/cleaner">Open Caretaker Portal</a>
</div>
<div style="text-align:center;margin-top:12px;padding:14px 24px;background:#f0f9f0;border-radius:8px;border:1px solid #c3e6cb">
  <p style="margin:0 0 10px;font-size:13px;color:#2d6a4f;font-weight:700">Add to Google Calendar</p>
  <a href="{_gcal_stay}" target="_blank" style="display:inline-block;margin:4px 6px;padding:9px 18px;background:#34a853;color:#fff;border-radius:6px;text-decoration:none;font-size:13px;font-weight:600">&#128197; Guest Stay</a>
  <a href="{_gcal_clean}" target="_blank" style="display:inline-block;margin:4px 6px;padding:9px 18px;background:#1a73e8;color:#fff;border-radius:6px;text-decoration:none;font-size:13px;font-weight:600">&#129529; Cleaning Day</a>
</div>
<p style="text-align:center;font-size:13px;color:#7aabb0;margin-top:18px;line-height:1.7">
  This is an automated notification from Coastal Haven.<br>
  Questions? Contact the owner at <a href="mailto:{SUPPORT_EMAIL}" style="color:{_C_SEA}">{SUPPORT_EMAIL}</a>
</p>"""

    html = _shell(
        IMG_HERO_CARETAKER,
        f'linear-gradient(160deg,{pcolor}28 0%,{_C_OCEAN}cc 100%)',
        f'New {plabel} Reservation',
        f'{guest} &nbsp;·&nbsp; {checkin} &#8594; {checkout}',
        f'{nights} night{"s" if nights != 1 else ""} &nbsp;·&nbsp; Unit 1408 &nbsp;·&nbsp; 14th Floor',
        body,
    )

    return _send(
        caretaker_email,
        f'New reservation: {checkin} → {checkout} ({nights}n) · {plabel}',
        html,
        f'New {plabel} reservation: {guest}, {checkin} → {checkout} ({nights} nights). Clean by 3 PM on {checkout}.',
    )


# ════════════════════════════════════════════════════════════════════════════
# PASSWORD RESET
# ════════════════════════════════════════════════════════════════════════════
IMG_HERO_RESET = 'https://images.unsplash.com/photo-1520454974749-611b7248ffdb?w=640&h=380&fit=crop&q=85'

def _password_reset_html(reset_url: str, name: str, account_label: str, expires_minutes: int) -> str:
    first = (name or 'there').split()[0]
    body = f"""
<p class="greeting">
  Hi {first},<br><br>
  We received a request to reset the password for your <strong>{account_label}</strong>
  at {PROPERTY_NAME}. Tap the button below to choose a new password and get back to the coast. 🌊
</p>

<div class="cta">
  <a class="cta-btn" href="{reset_url}">Reset My Password</a>
</div>

<p style="text-align:center;font-size:13px;color:#7aabb0;margin:18px 0 26px;line-height:1.7">
  This secure link expires in <strong>{expires_minutes} minutes</strong> and can be used once.
</p>

<div class="info-box info-box-teal">
  <h3>&#128274; Button not working?</h3>
  <ul>
    <li>Copy and paste this link into your browser:</li>
  </ul>
  <p style="margin:8px 0 0;font-size:13px;word-break:break-all">
    <a href="{reset_url}" style="color:{_C_SEA};font-weight:600">{reset_url}</a>
  </p>
</div>

<div class="info-box info-box-sand">
  <h3>&#9888; Didn't request this?</h3>
  <ul>
    <li>You can safely ignore this email — your password will stay unchanged.</li>
    <li>No one can reset your password without the link above.</li>
    <li>Questions? Reach us at <a href="mailto:{SUPPORT_EMAIL}" style="color:#8a5e00;font-weight:600">{SUPPORT_EMAIL}</a></li>
  </ul>
</div>"""

    return _shell(IMG_HERO_RESET,
        f'linear-gradient(160deg,rgba(5,30,40,.14) 0%,{_C_OCEAN}cc 100%)',
        'Password Reset', 'Let\'s get you back into your account',
        f'{account_label} &nbsp;&middot;&nbsp; Secure reset link inside', body)

def send_password_reset(to_email: str, reset_url: str, name: str = '', account_label: str = 'account', expires_minutes: int = 60) -> bool:
    if not to_email:
        return False
    html = _password_reset_html(reset_url, name, account_label, expires_minutes)
    text = f"""Reset your {account_label} password — {PROPERTY_NAME}

Hi {(name or 'there').split()[0]},

We received a request to reset your password. Open this link to choose a new one
(expires in {expires_minutes} minutes, single use):

{reset_url}

Didn't request this? You can safely ignore this email — your password won't change.
Questions? {SUPPORT_EMAIL}"""
    return _send(to_email, f'Reset your password — {PROPERTY_NAME}', html, text)

def preview_password_reset() -> str:
    return _password_reset_html('https://orangebeachstay.com/reset-password?token=sample-token',
        'Sri Harsha', 'Caretaker Portal', 60)


def _username_reminder_html(login_id: str, name: str, account_label: str, signin_path: str) -> str:
    first = (name or 'there').split()[0]
    signin_url = f"{PROPERTY_URL}{signin_path}"
    body = f"""
<p class="greeting">
  Hi {first},<br><br>
  You asked us to remind you of the login ID for your <strong>{account_label}</strong>
  at {PROPERTY_NAME}. Here it is: 🌊
</p>

<div class="ref-box">
  <div class="ref-label">Your login ID</div>
  <div class="ref-number">{login_id}</div>
  <div style="font-size:12px;color:#6a9eaa;margin-top:6px">Tip: you can also sign in with the email address on your account</div>
</div>

<div class="cta">
  <a class="cta-btn" href="{signin_url}">Go to Sign In</a>
</div>

<div class="info-box info-box-sand">
  <h3>&#9888; Didn't request this?</h3>
  <ul>
    <li>You can safely ignore this email — nothing has changed on your account.</li>
    <li>Questions? Reach us at <a href="mailto:{SUPPORT_EMAIL}" style="color:#8a5e00;font-weight:600">{SUPPORT_EMAIL}</a></li>
  </ul>
</div>"""
    return _shell(IMG_HERO_RESET,
        f'linear-gradient(160deg,rgba(5,30,40,.14) 0%,{_C_OCEAN}cc 100%)',
        'Your Login ID', 'A quick reminder for your account',
        f'{account_label} &nbsp;&middot;&nbsp; Login ID reminder', body)

def send_username_reminder(to_email: str, login_id: str, name: str = '', account_label: str = 'account', signin_path: str = '/') -> bool:
    if not to_email:
        return False
    html = _username_reminder_html(login_id, name, account_label, signin_path)
    text = f"""Your {account_label} login ID — {PROPERTY_NAME}

Hi {(name or 'there').split()[0]},

Your login ID is: {login_id}

You can also sign in with the email address on your account.
Sign in: {PROPERTY_URL}{signin_path}

Didn't request this? You can safely ignore this email.
Questions? {SUPPORT_EMAIL}"""
    return _send(to_email, f'Your login ID — {PROPERTY_NAME}', html, text)

def preview_username_reminder() -> str:
    return _username_reminder_html('sriharsha', 'Sri Harsha', 'Caretaker Portal', '/caretaker')


# ════════════════════════════════════════════════════════════════════════════
# PREVIEW helpers (return raw HTML, no send)
# ════════════════════════════════════════════════════════════════════════════
def preview_booking_confirmation() -> str:
    dummy = {'id': 1001, 'email': 'guest@example.com', 'guest_name': 'Sarah & Michael',
             'checkin': '2025-09-12', 'checkout': '2025-09-19', 'guests': 4, 'total': 2847.50}
    from datetime import date as _d
    nights = (_d.fromisoformat(dummy['checkout']) - _d.fromisoformat(dummy['checkin'])).days
    ref = f"#CHV-{str(dummy['id']).zfill(4)}"
    # reuse the logic inline
    booking = dummy
    name = booking.get('guest_name', 'Guest'); first = name.split()[0]
    ci = _fmt(booking['checkin']); co = _fmt(booking['checkout'])
    total = f"${booking['total']:.2f}"; guests = booking.get('guests', 1)
    body = f"""
<p class="greeting">Hi {first} 👋<br>Your stay at <strong>{PROPERTY_NAME}</strong> is confirmed and payment has been processed. We can't wait to welcome you to the Gulf Coast!</p>
<div class="ref-box"><div class="ref-label">Booking Reference</div><div class="ref-number">{ref}</div></div>
<table class="date-band" width="100%" cellpadding="0" cellspacing="0"><tr>
  <td class="date-cell" width="45%"><div class="date-label">Check-in</div><div class="date-value">{ci}</div><div class="date-note">After 4:00 PM</div></td>
  <td class="date-divider" width="1"></td>
  <td class="date-cell" width="45%"><div class="date-label">Check-out</div><div class="date-value">{co}</div><div class="date-note">By 10:00 AM</div></td>
</tr></table>
<table class="detail-table" width="100%" cellpadding="0" cellspacing="0">
<tr class="detail-row"><td>Property</td><td>{PROPERTY_NAME}</td></tr>
<tr class="detail-row"><td>Location</td><td>14th Floor · Gulf Front</td></tr>
<tr class="detail-row"><td>Nights</td><td>{nights} nights</td></tr>
<tr class="detail-row"><td>Guests</td><td>{guests}</td></tr>
<tr class="detail-row"><td>Guest name</td><td>{name}</td></tr>
<tr class="detail-row detail-total"><td>Total charged</td><td>{total}</td></tr>
</table>
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;border-radius:12px;overflow:hidden;border:1px solid #c8e4e8"><tr><td class="wave-bg"><div class="wave-bg-inner">
  <div class="info-box info-box-teal" style="margin:0"><h3>📋 Before you arrive</h3><ul>
    <li>Door code &amp; full check-in instructions sent <strong>48 hours before</strong> arrival</li>
    <li>Covered parking included — no reservation needed</li>
    <li>Pool, hot tub &amp; direct Gulf beach access available 24/7</li>
    <li>Full kitchen stocked with starter supplies for your first night</li>
  </ul></div>
</div></td></tr></table>
<div class="info-box info-box-sand"><h3>🚫 Cancellation policy</h3><ul>
  <li>Full refund if cancelled <strong>30+ days</strong> before check-in</li>
  <li>50% refund if cancelled <strong>14–30 days</strong> before check-in</li>
  <li>Non-refundable inside <strong>14 days</strong> of check-in</li>
</ul></div>
<div class="cta"><a class="cta-btn" href="{PROPERTY_URL}">View Booking Details</a></div>"""
    return _shell(IMG_HERO_TEAL, 'linear-gradient(180deg,rgba(5,30,40,.15) 0%,rgba(5,50,60,.72) 100%)',
        'Booking Confirmed ✓', 'Your Gulf Coast getaway is set!', f'{nights} nights · {booking["checkin"]} → {booking["checkout"]}', body)

def preview_pre_arrival() -> str:
    dummy = {'id': 1001, 'email': '', 'guest_name': 'Sarah & Michael', 'checkin': '2025-09-12', 'checkout': '2025-09-19', 'guests': 4, 'total': 2847.50}
    return _build_pre_arrival_html(dummy, door_code='4782#', wifi_name='PhoenixV_1408', wifi_pass='OrangeBeach2025')

def _build_pre_arrival_html(booking: dict, door_code='', wifi_name='', wifi_pass='') -> str:
    name = booking.get('guest_name', 'Guest'); first = name.split()[0]
    ci = _fmt(booking['checkin']); ref = f"#CHV-{str(booking['id']).zfill(4)}"
    door_section = f"""<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;border-radius:12px;overflow:hidden;border:1px solid #b0dce4"><tr><td class="wave-bg"><div class="wave-bg-inner">
  <table width="100%" cellpadding="0" cellspacing="0"><tr>
    <td style="width:33%;text-align:center;padding:18px 10px;background:rgba(13,95,107,.08);border-radius:10px">
      <div style="font-size:26px;margin-bottom:6px">🔑</div>
      <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5a8a90;margin-bottom:4px">Door Code</div>
      <div style="font-family:Georgia,serif;font-size:22px;font-weight:700;color:#0d5f6b;letter-spacing:3px">{door_code}</div>
    </td>
    <td width="12"></td>
    <td style="width:33%;text-align:center;padding:18px 10px;background:rgba(13,95,107,.08);border-radius:10px">
      <div style="font-size:26px;margin-bottom:6px">📶</div>
      <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5a8a90;margin-bottom:4px">WiFi Network</div>
      <div style="font-family:Georgia,serif;font-size:16px;font-weight:700;color:#0d5f6b">{wifi_name}</div>
    </td>
    <td width="12"></td>
    <td style="width:33%;text-align:center;padding:18px 10px;background:rgba(13,95,107,.08);border-radius:10px">
      <div style="font-size:26px;margin-bottom:6px">🔐</div>
      <div style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5a8a90;margin-bottom:4px">WiFi Password</div>
      <div style="font-family:Georgia,serif;font-size:16px;font-weight:700;color:#0d5f6b">{wifi_pass}</div>
    </td>
  </tr></table>
</div></td></tr></table>""" if door_code else ''
    body = f"""<p class="greeting">Hi {first}, your Gulf Coast escape is <strong>tomorrow!</strong> 🌊<br>Here's everything you need to walk right in and start relaxing.</p>
<div class="ref-box"><div class="ref-label">Your reservation</div><div class="ref-number">{ref} · {ci}</div></div>
{door_section}
<div class="info-box info-box-teal"><h3>🏠 Check-in steps</h3><ul>
  <li>Check-in is after <strong>4:00 PM</strong></li>
  <li>Park in the covered garage — reserved spot marked 1408</li>
  <li>Take the elevator to the <strong>14th floor</strong>, unit <strong>1408</strong></li>
  <li>Enter your door code on the keypad — no physical key needed</li>
  <li>Welcome binder on the kitchen counter has everything you need</li>
</ul></div>
<div class="info-box info-box-sand"><h3>🌅 What awaits you</h3><ul>
  <li>Gulf-front balcony with panoramic ocean views</li>
  <li>Heated pool &amp; hot tub open 7 AM – 10 PM</li>
  <li>Private beach access via east boardwalk</li>
  <li>Beach chairs &amp; umbrella in the storage closet</li>
</ul></div>
<div class="cta"><a class="cta-btn" href="{PROPERTY_URL}">View Full Property Guide</a></div>"""
    return _shell(IMG_HERO_ARRIVAL, 'linear-gradient(180deg,rgba(5,20,50,.10) 0%,rgba(5,35,80,.68) 100%)',
        "You're Almost Here!", 'Check-in details for your Gulf Coast stay', f'Arriving tomorrow · {ci} · Unit 1408', body)

def preview_checkout_reminder() -> str:
    dummy = {'id': 1001, 'email': '', 'guest_name': 'Sarah & Michael', 'checkin': '2025-09-12', 'checkout': '2025-09-19', 'guests': 4, 'total': 2847.50}
    name = dummy['guest_name']; first = name.split()[0]; co = _fmt(dummy['checkout']); ref = f"#CHV-{str(dummy['id']).zfill(4)}"
    body = f"""<p class="greeting">Hi {first}, hope you've had an incredible time on the Gulf! 🌊<br>Just a friendly reminder that check-out is <strong>tomorrow by 10:00 AM</strong>.</p>
<div class="ref-box"><div class="ref-label">Check-out</div><div class="ref-number">{co} · By 10:00 AM</div></div>
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px;border-radius:12px;overflow:hidden;border:1px solid #b0dce4"><tr><td class="wave-bg"><div class="wave-bg-inner">
  <div class="info-box info-box-teal" style="margin:0"><h3>✅ Check-out checklist</h3><ul>
    <li>Strip the beds &amp; leave linens in the laundry room</li>
    <li>Run the dishwasher with any dirty dishes</li>
    <li>Take out all trash to the hallway bin</li>
    <li>Return beach chairs &amp; umbrella to the storage closet</li>
    <li>Close &amp; lock all windows and the balcony door</li>
    <li>The door will lock automatically — no need to return a key</li>
  </ul></div>
</div></td></tr></table>
<div class="info-box info-box-sand"><h3>🏖️ Squeeze in one last sunrise</h3><ul>
  <li>Sunrise on the 14th-floor balcony is worth setting an early alarm</li>
  <li>The beach is at its most peaceful before 8 AM</li>
</ul></div>
<div class="cta"><a class="cta-btn" href="{PROPERTY_URL}/#book">Book Your Next Stay</a></div>"""
    return _shell(IMG_HERO_SUNSET, 'linear-gradient(180deg,rgba(80,30,5,.12) 0%,rgba(60,20,5,.65) 100%)',
        'Check-out Tomorrow', 'Thanks for staying — see you next time!', f'Check-out by 10:00 AM · {co}', body)

# ════════════════════════════════════════════════════════════════════════════
# MARKETING CAMPAIGNS
# ════════════════════════════════════════════════════════════════════════════
def _marketing_html(campaign: dict, guest_name: str) -> str:
    first = (guest_name or 'Valued Guest').split()[0]
    headline = campaign['headline']
    body_html = campaign['body_html']
    year = datetime.now().year
    body = f"""
<p class="greeting">Hi {first},</p>

{body_html}

<div class="cta">
  <a class="cta-btn" href="{PROPERTY_URL}/book">Book Now &rarr;</a>
</div>

<p style="text-align:center;font-size:12px;color:#8aacb4;margin-top:20px;line-height:1.7">
  You're receiving this because you've stayed at or inquired about Coastal Haven.<br>
  Reply to unsubscribe.
</p>"""
    return _shell(IMG_HERO_TEAL,
        f'linear-gradient(160deg,rgba(5,30,40,.12) 0%,{_C_OCEAN}cc 100%)',
        headline, PROPERTY_NAME,
        'Orange Beach, AL &nbsp;&middot;&nbsp; Gulf-front &nbsp;&middot;&nbsp; 14th Floor',
        body)

def send_marketing_campaign(campaign: dict, to_email: str, guest_name: str) -> bool:
    if not to_email:
        return False
    try:
        html = _marketing_html(campaign, guest_name)
        return _send(to_email, campaign['subject'], html)
    except Exception as e:
        log.error('Marketing campaign send failed to %s: %s', to_email, e)
        return False


def preview_review_request() -> str:
    dummy = {'id': 1001, 'email': '', 'guest_name': 'Sarah & Michael', 'checkin': '2025-09-12', 'checkout': '2025-09-19'}
    name = dummy['guest_name']; first = name.split()[0]; ref = f"#CHV-{str(dummy['id']).zfill(4)}"
    body = f"""<p class="greeting">Hi {first}, we hope your stay left you feeling rested, salty-haired, and sun-kissed. 🌅<br><br>If you have a moment, we'd love to hear about your experience.</p>
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 28px"><tr>
  <td style="text-align:center;padding:20px 10px;background:#f0fafc;border-radius:10px"><div style="font-family:Georgia,serif;font-size:28px;font-weight:700;color:#0d5f6b">4.96</div><div style="font-size:11px;color:#7aabb0;text-transform:uppercase;letter-spacing:1px;margin-top:5px">Avg Rating</div></td>
  <td width="14"></td>
  <td style="text-align:center;padding:20px 10px;background:#f0fafc;border-radius:10px"><div style="font-size:22px;color:#f5a623">★★★★★</div><div style="font-size:11px;color:#7aabb0;text-transform:uppercase;letter-spacing:1px;margin-top:5px">5-Star Reviews</div></td>
  <td width="14"></td>
  <td style="text-align:center;padding:20px 10px;background:#f0fafc;border-radius:10px"><div style="font-family:Georgia,serif;font-size:28px;font-weight:700;color:#0d5f6b">14th</div><div style="font-size:11px;color:#7aabb0;text-transform:uppercase;letter-spacing:1px;margin-top:5px">Floor Views</div></td>
</tr></table>
<table width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 24px;border-radius:12px;overflow:hidden;border:1px solid #b0dce4"><tr><td class="wave-bg"><div class="wave-bg-inner">
  <p style="font-size:14px;color:#2a4a4e;margin:0 0 16px;font-style:italic">"Your honest feedback helps future guests and helps us keep improving. It means everything to us."</p>
  <table width="100%" cellpadding="0" cellspacing="0"><tr>
    <td style="width:48%;text-align:center"><a href="#" style="display:block;background:#FF5A5F;color:#fff;text-decoration:none;padding:13px 20px;border-radius:999px;font-weight:700;font-size:14px">⭐ Review on Airbnb</a></td>
    <td width="12"></td>
    <td style="width:48%;text-align:center"><a href="#" style="display:block;background:#3D5A80;color:#fff;text-decoration:none;padding:13px 20px;border-radius:999px;font-weight:700;font-size:14px">⭐ Review on VRBO</a></td>
  </tr></table>
</div></td></tr></table>
<div class="info-box info-box-teal"><h3>🔄 Coming back?</h3><ul>
  <li>Book direct at <a href="{PROPERTY_URL}" style="color:#0d5f6b">{PROPERTY_URL}</a> and save <strong>10%</strong></li>
  <li>Use code <strong>RETURN10</strong> as a returning guest</li>
</ul></div>
<div class="cta"><a class="cta-btn" href="{PROPERTY_URL}/#book">Book Your Return Stay →</a></div>"""
    return _shell(IMG_HERO_REVIEW, 'linear-gradient(180deg,rgba(80,40,5,.10) 0%,rgba(50,20,5,.62) 100%)',
        'Thanks for Staying!', 'We hope the Gulf treated you well 🌊', f'Booking {ref} · We\'d love your review', body)

# ════════════════════════════════════════════════════════════════════════════
# HOLIDAY TEMPLATES
# ════════════════════════════════════════════════════════════════════════════

IMG_HERO_CHRISTMAS = 'https://images.unsplash.com/photo-1476673160081-cf065607f449?w=700&h=380&fit=crop&q=85'  # golden Gulf sunset
IMG_HERO_SPRING    = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=700&h=380&fit=crop&q=85'  # turquoise Gulf water
IMG_HERO_FIREWORKS = 'https://images.unsplash.com/photo-1499793983690-e29da59ef1c2?w=700&h=380&fit=crop&q=85'  # sunset beach

HOLIDAY_TEMPLATES: dict[str, dict] = {
    'christmas': {
        'name': 'Christmas & Holiday Season',
        'emoji': '🎄',
        'timing': 'Send early–mid December',
        'subject': '✨ Warmest Holiday Wishes from Coastal Haven',
        'headline': 'Wishing You a Joyful Holiday Season',
        'hero_img': IMG_HERO_CHRISTMAS,
        'hero_gradient': 'linear-gradient(180deg,rgba(5,30,60,.12) 0%,rgba(5,15,45,.44) 100%)',
        'body_html': """<p class="greeting">As the holidays arrive, we're thinking of every guest who shared a sunrise or sunset with us on the Gulf this year. Whether you spent your stay with family, friends, or that someone special — we're grateful you chose Coastal Haven.</p>
<div class="wave-bg" style="border-radius:16px;overflow:hidden;margin:0 0 28px"><div class="wave-bg-inner">
  <div style="text-align:center;padding:8px 0"><div style="font-size:38px;margin-bottom:10px">🌊</div>
  <div style="font-family:Georgia,serif;font-size:18px;font-weight:700;color:#0a4f5e;line-height:1.5">"May your holidays be as peaceful as a Gulf Coast morning."</div></div>
</div></div>
<div class="info-box info-box-teal"><h3>🎁 Give the Gift of the Beach</h3><ul>
  <li>Book your 2027 summer dates now — availability is filling fast</li>
  <li>Direct bookings save 10% vs Airbnb — more for the holidays</li>
  <li>Perfect gift idea for families and couples who love the coast</li>
</ul></div>""",
    },
    'new_year': {
        'name': "New Year's Greetings",
        'emoji': '🥂',
        'timing': 'Send late December – early January',
        'subject': '🎉 Happy New Year from Orange Beach — New Adventures Await',
        'headline': 'Start the New Year by the Sea',
        'hero_img': IMG_HERO_FIREWORKS,
        'hero_gradient': 'linear-gradient(180deg,rgba(10,15,60,.14) 0%,rgba(5,10,50,.44) 100%)',
        'body_html': """<p class="greeting">Here's to a brand-new year filled with sun-soaked mornings, salty air, and the kind of rest you only find steps from the Gulf. We hope 2027 brings you everything you've been waiting for — and a few unexpected beautiful moments too.</p>
<div class="info-box info-box-sand"><h3>🌅 New Year, New Beach Trip</h3><ul>
  <li>Start the year with something to look forward to — book your summer stay</li>
  <li>Memorial Day, July 4th, and Labor Day weekends book out early</li>
  <li>Use code <strong>RETURN10</strong> if you've stayed with us before</li>
</ul></div>
<div class="wave-bg" style="border-radius:16px;overflow:hidden;margin:0 0 28px"><div class="wave-bg-inner">
  <div style="text-align:center"><div style="font-family:Georgia,serif;font-size:28px;font-weight:700;color:#0a4f5e">Happy New Year</div>
  <div style="font-size:14px;color:#5a8a94;margin-top:8px;font-style:italic">From all of us at Coastal Haven · Orange Beach, Alabama</div></div>
</div></div>""",
    },
    'valentines': {
        'name': "Valentine's Day — Couples Escape",
        'emoji': '💕',
        'timing': 'Send late January – early February',
        'subject': "💕 Escape to the Beach This Valentine's Day",
        'headline': 'A Romantic Gulf Getaway Awaits',
        'hero_img': IMG_HERO_SUNSET,
        'hero_gradient': 'linear-gradient(180deg,rgba(80,10,30,.10) 0%,rgba(60,5,20,.46) 100%)',
        'body_html': """<p class="greeting">Imagine watching the sun melt into the Gulf from a 14th-floor private balcony — the kind of evening that doesn't need a plan, just the right person beside you. This Valentine's Day, trade the crowded restaurant for the sound of waves and an endless horizon.</p>
<div class="info-box info-box-teal"><h3>🌅 Perfect for Two</h3><ul>
  <li>Private gulf-front balcony — sunrise and sunset views</li>
  <li>Full kitchen for a romantic dinner in with Gulf views</li>
  <li>Hot tub on-site, quiet mornings on the sand</li>
  <li>Book direct and save 10% — no Airbnb fees</li>
</ul></div>""",
    },
    'spring_break': {
        'name': 'Spring Break — Family Season',
        'emoji': '🌊',
        'timing': 'Send February – March',
        'subject': '🌊 Spring Break on the Gulf — Reserve Your Family\'s Spot',
        'headline': 'Spring Break Starts at the Water\'s Edge',
        'hero_img': IMG_HERO_SPRING,
        'hero_gradient': 'linear-gradient(180deg,rgba(5,40,30,.08) 0%,rgba(5,30,55,.44) 100%)',
        'body_html': """<p class="greeting">Spring break is just around the corner — and the Gulf is already calling. Coastal Haven sleeps up to 10 guests across 3 bedrooms, with direct beach access, a heated pool, and the kind of wide-open space that makes every family trip feel easy.</p>
<div class="info-box info-box-teal"><h3>🏖️ Why Families Love It Here</h3><ul>
  <li>Sleeps up to 10 — perfect for extended families</li>
  <li>Steps to sugar-white sand with calm Gulf waters</li>
  <li>Heated pool, splash pad, kids' play areas on-site</li>
  <li>Full kitchen — save on dining out</li>
</ul></div>
<div class="info-box info-box-sand"><h3>⚡ Spring break weeks fill fast</h3><ul>
  <li>March and early April dates are going quickly</li>
  <li>Book direct and save 10% vs Airbnb or VRBO</li>
</ul></div>""",
    },
    'memorial_day': {
        'name': 'Memorial Day — Summer Kick-Off',
        'emoji': '🇺🇸',
        'timing': 'Send 4–6 weeks before Memorial Day',
        'subject': '🇺🇸 Memorial Day Weekend — Summer at Coastal Haven Starts Here',
        'headline': 'Kick Off Summer on the Gulf Coast',
        'hero_img': IMG_HERO_TEAL,
        'hero_gradient': 'linear-gradient(180deg,rgba(5,30,80,.10) 0%,rgba(5,20,60,.44) 100%)',
        'body_html': """<p class="greeting">Memorial Day weekend marks the official start of Gulf Coast summer — warm water, long evenings on the balcony, and that first real beach day that makes the whole year worth it. Coastal Haven is the perfect home base for your family's kick-off weekend.</p>
<div class="info-box info-box-teal"><h3>🌅 Memorial Day at Coastal Haven</h3><ul>
  <li>Direct beach access — no driving, no parking hassle</li>
  <li>14th-floor panoramic Gulf views from the private balcony</li>
  <li>Sleeps up to 10 — bring the whole family</li>
  <li>Heated pool, hot tub, and resort amenities</li>
</ul></div>""",
    },
    'july_4': {
        'name': 'Fourth of July',
        'emoji': '🎆',
        'timing': 'Send 3–4 weeks before July 4th',
        'subject': '🎆 Fourth of July on the Gulf — Fireworks, Sand & Sea',
        'headline': "Celebrate America's Birthday on the Beach",
        'hero_img': IMG_HERO_FIREWORKS,
        'hero_gradient': 'linear-gradient(180deg,rgba(10,10,60,.12) 0%,rgba(5,5,45,.44) 100%)',
        'body_html': """<p class="greeting">There's nowhere quite like the Gulf Coast on the Fourth of July — fireworks over the water, kids running on the sand as the sun goes down, and the whole sky lighting up over the horizon. Coastal Haven puts you right at the center of it all.</p>
<div class="info-box info-box-teal"><h3>🎇 July 4th Weekend</h3><ul>
  <li>Watch fireworks from the 14th-floor balcony or the beach below</li>
  <li>Steps from the sand — no driving on the busiest beach day of the year</li>
  <li>Peak summer availability — book early</li>
  <li>Use code <strong>RETURN10</strong> for returning guests</li>
</ul></div>""",
    },
    'labor_day': {
        'name': "Labor Day — Last of Summer",
        'emoji': '☀️',
        'timing': 'Send 3–4 weeks before Labor Day',
        'subject': '☀️ One Last Summer Splash — Labor Day at Coastal Haven',
        'headline': "Make the Most of Summer's Final Weekend",
        'hero_img': IMG_HERO_TEAL,
        'hero_gradient': 'linear-gradient(180deg,rgba(5,40,20,.08) 0%,rgba(5,30,55,.44) 100%)',
        'body_html': """<p class="greeting">Summer isn't over yet — Labor Day weekend on the Gulf is some of the best beach weather of the year. The water is warm, the crowds have thinned, and the sunsets turn the sky every shade of gold and coral. It's the perfect final chapter to a great summer.</p>
<div class="info-box info-box-teal"><h3>🌊 End Summer Right</h3><ul>
  <li>September Gulf water stays warm through the month</li>
  <li>Smaller crowds, same gorgeous beach — a locals' favorite weekend</li>
  <li>Sleeps up to 10 — the whole family for one last trip</li>
  <li>Direct booking saves 10% vs Airbnb and VRBO</li>
</ul></div>""",
    },
    'thanksgiving': {
        'name': 'Thanksgiving at the Beach',
        'emoji': '🦃',
        'timing': 'Send 3–4 weeks before Thanksgiving',
        'subject': '🦃 A Beachside Thanksgiving — Grateful for Gulf Sunsets',
        'headline': 'Thanksgiving at Coastal Haven',
        'hero_img': IMG_HERO_SUNSET,
        'hero_gradient': 'linear-gradient(180deg,rgba(80,30,5,.10) 0%,rgba(60,20,5,.44) 100%)',
        'body_html': """<p class="greeting">What if Thanksgiving this year meant waking up to a Gulf Coast sunrise, sharing a meal in a fully equipped kitchen with the ocean as your backdrop, and spending the long weekend somewhere that feels like a world away from the everyday? Coastal Haven makes it easy.</p>
<div class="info-box info-box-sand"><h3>🌅 Thanksgiving on the Gulf</h3><ul>
  <li>Full kitchen — plenty of space for a real Thanksgiving meal</li>
  <li>3 bedrooms for the whole family, plus a pull-out for extra guests</li>
  <li>November Gulf sunsets are some of the most spectacular of the year</li>
  <li>Quieter beaches, peaceful mornings, and warm fall light</li>
</ul></div>""",
    },
    'rebooking': {
        'name': 'Come Back — Re-Booking',
        'emoji': '🌅',
        'timing': 'Send to past guests anytime',
        'subject': '🌅 We Miss You at Coastal Haven — Come Back to the Beach',
        'headline': "It's Been a While Since Your Last Beach Trip",
        'hero_img': IMG_HERO_REVIEW,
        'hero_gradient': 'linear-gradient(180deg,rgba(80,40,5,.08) 0%,rgba(50,20,5,.42) 100%)',
        'body_html': """<p class="greeting">It feels like it's been too long since your last Gulf Coast morning. The 14th-floor balcony is still here, the Gulf is still beautiful, and there's something about coming back to a place where you've made good memories that feels a little like coming home.</p>
<div class="info-box info-box-teal"><h3>🏖️ Welcome Back Perks</h3><ul>
  <li>Use code <strong>RETURN10</strong> for a 10% returning-guest discount</li>
  <li>Book direct — no Airbnb or VRBO fees</li>
  <li>Same condo, same views, same easy beach access you remember</li>
</ul></div>
<div class="wave-bg" style="border-radius:16px;overflow:hidden;margin:0 0 28px"><div class="wave-bg-inner">
  <div style="text-align:center;font-size:14px;color:#2a4a4e;font-style:italic">"The ocean is calling. And this time, you should answer it."</div>
</div></div>""",
    },
    'summer_promo': {
        'name': 'Summer — Book Early & Save',
        'emoji': '🏖️',
        'timing': 'Send January – March for summer bookings',
        'subject': '🏖️ Summer on the Gulf — Book Early for the Best Dates',
        'headline': 'Your Gulf Coast Summer Starts Here',
        'hero_img': IMG_HERO_TEAL,
        'hero_gradient': 'linear-gradient(180deg,rgba(5,30,60,.08) 0%,rgba(5,25,50,.44) 100%)',
        'body_html': """<p class="greeting">Summer on the Alabama Gulf Coast is everything you want it to be — sugar-white sand, emerald water, long warm evenings and the kind of slow pace that reminds you why vacation matters. Coastal Haven's summer dates are starting to book, and the best weeks go first.</p>
<div class="info-box info-box-teal"><h3>☀️ Why Book Now</h3><ul>
  <li>Peak summer weeks (July 4th, Memorial Day) sell out months ahead</li>
  <li>Book direct and save 10% vs Airbnb or VRBO — no service fees</li>
  <li>Use code <strong>RETURN10</strong> as a returning guest for extra savings</li>
  <li>Instant booking — confirm your dates today</li>
</ul></div>""",
    },
}


def build_campaign_email_html(campaign: dict, guest_name: str) -> str:
    """Render a full HTML email from a campaign dict."""
    first = (guest_name or 'Valued Guest').split()[0]
    tpl_key = campaign.get('template_key', 'custom')
    tpl = HOLIDAY_TEMPLATES.get(tpl_key, {})
    hero_img = tpl.get('hero_img', IMG_HERO_TEAL)
    hero_gradient = tpl.get('hero_gradient', f'linear-gradient(160deg,rgba(5,30,40,.12) 0%,{_C_OCEAN}cc 100%)')
    headline = campaign.get('headline') or tpl.get('headline', PROPERTY_NAME)
    body_html = campaign.get('body_html', '')
    cta_text = campaign.get('cta_text') or 'Book Now →'
    cta_url  = campaign.get('cta_url')  or PROPERTY_URL
    body = f"""
<p class="greeting">Hi {first},</p>
{body_html}
<div class="cta"><a class="cta-btn" href="{cta_url}">{cta_text}</a></div>
<p style="text-align:center;font-size:12px;color:#8aacb4;margin-top:20px;line-height:1.7">
  You're receiving this because you've stayed at or inquired about Coastal Haven.<br>Reply to unsubscribe.
</p>"""
    return _shell(hero_img, hero_gradient, headline, PROPERTY_NAME,
        'Orange Beach, AL &nbsp;·&nbsp; Gulf-front &nbsp;·&nbsp; 14th Floor', body)


def send_campaign_to_guest(campaign: dict, to_email: str, guest_name: str) -> bool:
    if not to_email:
        return False
    try:
        html = build_campaign_email_html(campaign, guest_name)
        subject = campaign.get('subject', f'A Message from {PROPERTY_NAME}')
        return _send(to_email, subject, html)
    except Exception as e:
        log.error('Campaign send failed %s: %s', to_email, e)
        return False


def send_approval_email(campaign: dict, audience_count: int, approve_url: str, admin_email: str) -> bool:
    """Send the admin an approval-request email with campaign preview and approve button."""
    if not admin_email:
        return False
    name = campaign.get('name', 'Campaign')
    subject_line = campaign.get('subject', '')
    audience_label = {'all_guests': 'All guests with email addresses',
                      'past_guests': 'Past guests only',
                      'future_guests': 'Upcoming / future guests'}.get(campaign.get('audience',''), campaign.get('audience',''))
    year = datetime.now().year
    preview_html = build_campaign_email_html(campaign, 'Sample Guest')

    body = f"""
<p class="greeting" style="font-size:17px;font-weight:700;color:#0a4f5e">Review &amp; Approve Campaign: <em>{name}</em></p>
<p class="greeting">A bulk email campaign is waiting for your approval before it goes out. Review the details below, then click <strong>Approve &amp; Send</strong> at the bottom if everything looks good.</p>

<div class="ref-box">
  <div class="ref-label">Campaign</div>
  <div class="ref-number" style="font-size:20px">{name}</div>
</div>

<table class="detail-table" style="margin:0 0 28px">
  <tr class="detail-row"><td>Subject line</td><td>{subject_line}</td></tr>
  <tr class="detail-row"><td>Audience</td><td>{audience_label}</td></tr>
  <tr class="detail-row"><td>Recipients</td><td><strong>{audience_count} guests</strong></td></tr>
  <tr class="detail-row"><td>Template</td><td>{campaign.get('template_key','custom').replace('_',' ').title()}</td></tr>
</table>

<div class="info-box info-box-sand"><h3>⚠️ This action is irreversible</h3><ul>
  <li>Clicking Approve below will immediately send to all {audience_count} recipients</li>
  <li>If you don't want to send, simply ignore this email — nothing will happen</li>
  <li>The approve link expires after one use</li>
</ul></div>

<div style="margin:28px 0;padding:20px;border:2px dashed #c8e8f0;border-radius:14px">
  <div style="font-size:11px;font-weight:800;letter-spacing:2px;color:#0a4f5e;text-transform:uppercase;margin-bottom:14px">📧 Email Preview (what your guests will see)</div>
  <div style="max-height:400px;overflow:hidden;border-radius:10px;border:1px solid #c8e4ec;position:relative">
    <div style="transform:scale(0.65);transform-origin:top left;width:154%;pointer-events:none">
      {preview_html}
    </div>
    <div style="position:absolute;bottom:0;left:0;right:0;height:60px;background:linear-gradient(transparent,#fff)"></div>
  </div>
</div>

<div class="cta" style="margin:32px 0 16px">
  <a class="cta-btn" href="{approve_url}" style="background:linear-gradient(135deg,#28704e 0%,#1a8a5a 100%);font-size:16px;padding:20px 56px">
    ✅ Approve &amp; Send to {audience_count} Guests
  </a>
</div>
<p style="text-align:center;font-size:12px;color:#8aacb4;line-height:1.7">
  This email was sent because you requested an approval for a marketing campaign.<br>
  If you did not request this, ignore it — no emails will be sent.
</p>"""

    html = _shell(IMG_HERO_TEAL,
        f'linear-gradient(160deg,rgba(5,30,40,.12) 0%,{_C_OCEAN}cc 100%)',
        f'Campaign Approval Required', PROPERTY_NAME,
        f'Review and approve before sending to {audience_count} guests',
        body)
    try:
        return _send(admin_email, f'[Action Required] Approve Campaign: {name}', html)
    except Exception as e:
        log.error('Approval email failed: %s', e)
        return False


def send_contact_notification(name: str, email: str, phone: str, message: str, admin_email: str) -> bool:
    """Notify the owner when a contact form is submitted."""
    if not admin_email:
        return False
    body = f"""
<p class="greeting" style="font-size:17px;font-weight:700;color:#0a4f5e">New Contact Form Submission</p>
<div class="ref-box">
  <div class="ref-label">From</div>
  <div class="ref-number" style="font-size:22px">{name}</div>
</div>
<table class="detail-table" style="margin:0 0 28px">
  <tr class="detail-row"><td>Email</td><td><a href="mailto:{email}" style="color:{_C_SEA}">{email}</a></td></tr>
  {'<tr class="detail-row"><td>Phone</td><td><a href="tel:' + phone + '" style="color:' + _C_SEA + '">' + phone + '</a></td></tr>' if phone else ''}
</table>
<div class="info-box info-box-teal"><h3>Message</h3>
  <p style="font-size:15px;color:#1a3840;line-height:1.8;white-space:pre-wrap">{message}</p>
</div>
<div class="cta"><a class="cta-btn" href="mailto:{email}">Reply to {name}</a></div>"""
    html = _shell(IMG_HERO_TEAL,
        f'linear-gradient(160deg,rgba(5,30,40,.12) 0%,{_C_OCEAN}88 100%)',
        'New Guest Inquiry', PROPERTY_NAME,
        'Someone just reached out via the contact form', body)
    try:
        return _send(admin_email, f'New inquiry from {name} — Coastal Haven', html)
    except Exception as e:
        log.error('Contact notification failed: %s', e)
        return False


# ── Gift card theme palette ──────────────────────────────────────────────────
_GC_THEMES: dict[str, dict] = {
    'beach':       {'emoji':'🌊','label':'Beach Getaway',       'bg1':'#00bcd4','bg2':'#006494','tc':'#ffffff','stripe':'#00bcd4,#5dd9ea,#f0a020'},
    'sunset':      {'emoji':'🌅','label':'Gulf Sunset',          'bg1':'#ff6e4a','bg2':'#c0580a','tc':'#ffffff','stripe':'#ff6e4a,#f0a020,#ff6e4a'},
    'birthday':    {'emoji':'🎂','label':'Birthday',             'bg1':'#9b59b6','bg2':'#e91e8c','tc':'#ffffff','stripe':'#9b59b6,#f1c40f,#e91e8c'},
    'christmas':   {'emoji':'🎄','label':'Christmas',           'bg1':'#27ae60','bg2':'#c0392b','tc':'#ffffff','stripe':'#c0392b,#f1c40f,#27ae60'},
    'hanukkah':    {'emoji':'🕎','label':'Hanukkah',             'bg1':'#1a5276','bg2':'#2980b9','tc':'#cce0f5','stripe':'#1a5276,#c0c0c0,#2980b9'},
    'valentines':  {'emoji':'❤️','label':"Valentine's Day",     'bg1':'#e91e8c','bg2':'#c62828','tc':'#ffffff','stripe':'#e91e8c,#ff4081,#c62828'},
    'mothers_day': {'emoji':'🌸','label':"Mother's Day",         'bg1':'#e91e8c','bg2':'#9b59b6','tc':'#ffffff','stripe':'#e91e8c,#9b59b6,#ff4081'},
    'fathers_day': {'emoji':'👔','label':"Father's Day",         'bg1':'#1a5276','bg2':'#27ae60','tc':'#ffffff','stripe':'#1a5276,#27ae60,#1a5276'},
    'easter':      {'emoji':'🐣','label':'Easter',               'bg1':'#9b59b6','bg2':'#f1c40f','tc':'#ffffff','stripe':'#9b59b6,#f1c40f,#27ae60'},
    'halloween':   {'emoji':'🎃','label':'Halloween',            'bg1':'#e67e22','bg2':'#1a1a1a','tc':'#ffd900','stripe':'#e67e22,#f1c40f,#1a1a1a'},
    'thanksgiving':{'emoji':'🦃','label':'Thanksgiving',         'bg1':'#c0392b','bg2':'#e67e22','tc':'#ffffff','stripe':'#c0392b,#e67e22,#f1c40f'},
    'fourth_july': {'emoji':'🎆','label':'4th of July',          'bg1':'#c0392b','bg2':'#1a3a7a','tc':'#ffffff','stripe':'#c0392b,#ffffff,#1a3a7a'},
    'new_year':    {'emoji':'🥂','label':"New Year's",           'bg1':'#1a1a2e','bg2':'#16213e','tc':'#f1c40f','stripe':'#1a1a2e,#f1c40f,#1a1a2e'},
    'st_patricks': {'emoji':'🍀','label':"St. Patrick's Day",    'bg1':'#27ae60','bg2':'#1a5e3a','tc':'#ffffff','stripe':'#27ae60,#f1c40f,#27ae60'},
    'mickey':      {'emoji':'🐭','label':'Mickey Mouse',         'bg1':'#c0392b','bg2':'#1a1a1a','tc':'#f1c40f','stripe':'#c0392b,#f1c40f,#1a1a1a'},
    'minnie':      {'emoji':'🎀','label':'Minnie Mouse',         'bg1':'#ff4081','bg2':'#c62828','tc':'#ffffff','stripe':'#ff4081,#ffffff,#c62828'},
    'stitch':      {'emoji':'💙','label':'Stitch',               'bg1':'#1a5276','bg2':'#2980b9','tc':'#5dd9ea','stripe':'#1a5276,#5dd9ea,#2980b9'},
    'frozen':      {'emoji':'❄️','label':'Frozen / Elsa',        'bg1':'#1a8ccb','bg2':'#005070','tc':'#e0f7fa','stripe':'#1a8ccb,#e0f7fa,#005070'},
    'moana':       {'emoji':'🌺','label':'Moana',                'bg1':'#00a8c8','bg2':'#e67e22','tc':'#ffffff','stripe':'#00a8c8,#f1c40f,#e67e22'},
    'nemo':        {'emoji':'🐠','label':'Finding Nemo',         'bg1':'#e67e22','bg2':'#1a5276','tc':'#ffffff','stripe':'#e67e22,#f1c40f,#1a5276'},
    'simba':       {'emoji':'🦁','label':'The Lion King',        'bg1':'#e67e22','bg2':'#8a4000','tc':'#f1c40f','stripe':'#e67e22,#f1c40f,#8a4000'},
    'ariel':       {'emoji':'🧜','label':'The Little Mermaid',   'bg1':'#00a8c8','bg2':'#9b59b6','tc':'#ffffff','stripe':'#00a8c8,#9b59b6,#5dd9ea'},
    'pooh':        {'emoji':'🍯','label':'Winnie the Pooh',      'bg1':'#f1c40f','bg2':'#e67e22','tc':'#5a4000','stripe':'#f1c40f,#e67e22,#f1c40f'},
    'tinkerbell':  {'emoji':'✨','label':'Tinkerbell',            'bg1':'#27ae60','bg2':'#1a3a0a','tc':'#f1c40f','stripe':'#27ae60,#f1c40f,#1a3a0a'},
    'woody':       {'emoji':'🤠','label':'Toy Story',            'bg1':'#c0392b','bg2':'#1a3a7a','tc':'#f1c40f','stripe':'#c0392b,#f1c40f,#1a3a7a'},
    'bambi':       {'emoji':'🦌','label':'Bambi',                'bg1':'#27ae60','bg2':'#8a6000','tc':'#ffffff','stripe':'#27ae60,#f1c40f,#8a6000'},
}

def _gc_theme(template: str) -> dict:
    return _GC_THEMES.get(template) or _GC_THEMES['beach']

def _gc_email_html(theme: dict, face_value: float, recipient_name: str, buyer_name: str,
                   message: str, code: str, expires: str) -> str:
    """Build a fully themed gift card email (no photo, gradient hero)."""
    bg1, bg2, tc, stripe = theme['bg1'], theme['bg2'], theme['tc'], theme['stripe']
    emoji, label = theme['emoji'], theme['label']
    first = recipient_name.split()[0] if recipient_name else 'Friend'
    msg_block = (
        f'<div style="background:rgba(255,255,255,.12);border-radius:12px;padding:16px 20px;'
        f'margin:0 0 24px;font-style:italic;font-size:15px;color:{tc};line-height:1.8;'
        f'border:1px solid rgba(255,255,255,.25)">'
        f'&ldquo;{message}&rdquo;</div>'
    ) if message else ''
    exp_line = f' &nbsp;·&nbsp; Expires: <strong>{expires}</strong>' if expires else ''
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{{margin:0;padding:0;background:#d4f1f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}
.wrap{{max-width:620px;margin:28px auto;border-radius:20px;overflow:hidden;
  box-shadow:0 12px 48px rgba(0,0,0,.18)}}
.stripe{{height:6px;background:linear-gradient(90deg,{stripe})}}
.hero{{background:linear-gradient(135deg,{bg1} 0%,{bg2} 100%);padding:48px 44px 40px;text-align:center}}
.hero-emoji{{font-size:72px;line-height:1;margin-bottom:14px}}
.hero-eyebrow{{font-size:10px;letter-spacing:3px;font-weight:800;text-transform:uppercase;
  color:{tc};opacity:.7;margin-bottom:10px}}
.hero-title{{font-family:Georgia,'Times New Roman',serif;font-size:30px;font-weight:700;
  color:{tc};margin:0 0 8px;text-shadow:0 2px 12px rgba(0,0,0,.2)}}
.hero-sub{{font-size:14px;color:{tc};opacity:.85;margin:0}}
.body{{background:#ffffff;padding:40px 44px}}
.greeting{{font-size:16px;line-height:1.8;color:#1a3840;margin:0 0 24px}}
.code-box{{background:linear-gradient(135deg,{bg1}22,{bg2}22);border:2px solid {bg1};
  border-radius:16px;padding:24px 28px;text-align:center;margin:0 0 28px}}
.code-label{{font-size:10px;font-weight:800;letter-spacing:2px;text-transform:uppercase;color:{bg2};margin-bottom:8px}}
.code-val{{font-family:Georgia,serif;font-size:30px;font-weight:700;color:{bg2};letter-spacing:4px;margin-bottom:8px}}
.code-meta{{font-size:13px;color:#5a7a80}}
.how{{background:#f0fbff;border-radius:14px;padding:22px 26px;margin:0 0 26px;border-left:4px solid {bg1}}}
.how h3{{margin:0 0 12px;font-size:15px;color:#004f62}}
.how ul{{margin:0;padding:0 0 0 18px;color:#2a5a68;font-size:14px;line-height:2}}
.cta{{text-align:center;margin:28px 0 0}}
.cta-btn{{display:inline-block;background:linear-gradient(135deg,{bg1},{bg2});color:{tc}!important;
  text-decoration:none;font-weight:700;font-size:15px;padding:14px 36px;
  border-radius:50px;letter-spacing:.5px;box-shadow:0 4px 20px rgba(0,0,0,.18)}}
.footer{{background:#004f62;padding:28px 44px;text-align:center}}
.footer-logo{{font-size:18px;color:#5dd9ea;font-weight:700;margin-bottom:8px}}
.footer-addr{{font-size:12px;color:#5dd9ea;opacity:.7;margin:0 0 12px}}
.footer-links a{{color:#5dd9ea;font-size:12px;text-decoration:none;margin:0 8px;opacity:.85}}
.footer-unsub{{font-size:11px;color:#5dd9ea;opacity:.5;margin-top:12px}}
</style></head><body>
<div class="wrap">
  <div class="stripe"></div>
  <div class="hero">
    <div class="hero-emoji">{emoji}</div>
    <div class="hero-eyebrow">Coastal Haven Gift Card · {label}</div>
    <div class="hero-title">${face_value:.0f} Beach Getaway</div>
    <div class="hero-sub">A gift from {buyer_name}</div>
  </div>
  <div class="body">
    <p class="greeting">Hi {first},</p>
    <p class="greeting"><strong>{buyer_name}</strong> has sent you a Coastal Haven gift card — a Gulf-front beach condo in Orange Beach, Alabama. Time to start planning your perfect beach trip!</p>
    {msg_block}
    <div class="code-box">
      <div class="code-label">Your Gift Card Code</div>
      <div class="code-val">{code}</div>
      <div class="code-meta">Value: <strong>${face_value:.0f}</strong>{exp_line}</div>
    </div>
    <div class="how">
      <h3>How to redeem</h3>
      <ul>
        <li>Visit <a href="{PROPERTY_URL}/book" style="color:{bg1}">{PROPERTY_URL}/book</a></li>
        <li>Choose your dates and enter your details</li>
        <li>Enter your code at checkout — it deducts automatically</li>
        <li>Combine with a credit card if you want to book a longer stay</li>
      </ul>
    </div>
    <div class="cta"><a class="cta-btn" href="{PROPERTY_URL}/book">Check Availability &amp; Redeem</a></div>
  </div>
  <div class="footer">
    <div class="footer-logo">&#127754; {PROPERTY_NAME}</div>
    <div class="footer-addr">{PROPERTY_ADDR}</div>
    <div class="footer-links">
      <a href="{PROPERTY_URL}">Book Direct</a>
      <a href="{PROPERTY_URL}/contact">Contact Host</a>
      <a href="{PROPERTY_URL}/faq">FAQs</a>
    </div>
    <div class="footer-unsub">You received this because someone sent you a gift card at {PROPERTY_URL}</div>
  </div>
</div>
</body></html>"""


def send_gift_card_to_recipient(card: dict) -> bool:
    """Send the gift card code to the recipient with themed email."""
    code = card.get('code','')
    face_value = card.get('face_value', 0)
    recipient_name = card.get('recipient_name','') or 'Friend'
    buyer_name = card.get('buyer_name','') or 'Someone special'
    message = card.get('message','')
    to_email = card.get('recipient_email','')
    expires = card.get('expires_at','')[:10] if card.get('expires_at') else ''
    template = card.get('template','beach') or 'beach'
    if not to_email:
        return False
    theme = _gc_theme(template)
    html = _gc_email_html(theme, face_value, recipient_name, buyer_name, message, code, expires)
    try:
        return _send(to_email, f'{theme["emoji"]} You\'ve got a ${face_value:.0f} Coastal Haven gift card!', html)
    except Exception as e:
        log.error('Gift card delivery failed %s: %s', to_email, e)
        return False


def send_gift_card_confirmation(card: dict) -> bool:
    """Confirm gift card purchase to the buyer."""
    code = card.get('code','')
    face_value = card.get('face_value', 0)
    buyer_name = card.get('buyer_name','') or 'Guest'
    recipient_name = card.get('recipient_name','')
    recipient_email = card.get('recipient_email','')
    to_email = card.get('buyer_email','')
    if not to_email:
        return False
    first = buyer_name.split()[0]
    body = f"""
<p class="greeting">Hi {first},</p>
<p class="greeting">Your gift card has been sent to <strong>{recipient_name}</strong> ({recipient_email}). What a thoughtful way to give someone a Gulf Coast getaway!</p>
<div class="ref-box">
  <div class="ref-label">Gift Card Sent</div>
  <div class="ref-number" style="font-size:28px">{recipient_name}</div>
  <div style="font-size:13px;color:#8a5e00;margin-top:8px">Code: <strong>{code}</strong> &nbsp;·&nbsp; Value: <strong>${face_value:.0f}</strong></div>
</div>
<div class="info-box info-box-teal"><h3>What happens next</h3><ul>
  <li>{recipient_name} received an email with their unique code and redemption instructions</li>
  <li>The code is valid for 1 year from today</li>
  <li>They can use it at checkout on {PROPERTY_URL}/book</li>
</ul></div>
<div class="cta"><a class="cta-btn" href="{PROPERTY_URL}/gift-cards">Send Another Gift Card</a></div>"""
    html = _shell(IMG_HERO_SUNSET,
        f'linear-gradient(180deg,rgba(80,30,5,.10) 0%,rgba(50,15,5,.44) 100%)',
        f'Gift card sent to {recipient_name}!', PROPERTY_NAME,
        f'${face_value:.0f} beach getaway on its way', body)
    try:
        return _send(to_email, f'Your Coastal Haven gift card has been sent!', html)
    except Exception as e:
        log.error('Gift card confirmation failed %s: %s', to_email, e)
        return False
