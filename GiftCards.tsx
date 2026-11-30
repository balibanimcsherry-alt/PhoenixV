import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Check, Gift } from 'lucide-react';
import Header from './Header';
import Footer from './Footer';
import SEOMeta from './SEOMeta';
import { api } from './api';

type TemplateDef = {
  id: string; label: string; emoji: string;
  cat: 'coastal' | 'holiday' | 'disney';
  bg1: string; bg2: string; tc: string;
};

const TEMPLATES: TemplateDef[] = [
  // Coastal
  { id:'beach',        label:'Beach Getaway',         emoji:'🌊', cat:'coastal',  bg1:'#00bcd4', bg2:'#006494', tc:'#ffffff' },
  { id:'sunset',       label:'Gulf Sunset',            emoji:'🌅', cat:'coastal',  bg1:'#ff6e4a', bg2:'#c0580a', tc:'#ffffff' },
  // Holidays
  { id:'birthday',     label:'Birthday',               emoji:'🎂', cat:'holiday',  bg1:'#9b59b6', bg2:'#e91e8c', tc:'#ffffff' },
  { id:'christmas',    label:'Christmas',              emoji:'🎄', cat:'holiday',  bg1:'#27ae60', bg2:'#c0392b', tc:'#ffffff' },
  { id:'hanukkah',     label:'Hanukkah',               emoji:'🕎', cat:'holiday',  bg1:'#1a5276', bg2:'#2980b9', tc:'#cce0f5' },
  { id:'valentines',   label:"Valentine's Day",        emoji:'❤️', cat:'holiday',  bg1:'#e91e8c', bg2:'#c62828', tc:'#ffffff' },
  { id:'mothers_day',  label:"Mother's Day",           emoji:'🌸', cat:'holiday',  bg1:'#e91e8c', bg2:'#9b59b6', tc:'#ffffff' },
  { id:'fathers_day',  label:"Father's Day",           emoji:'👔', cat:'holiday',  bg1:'#1a5276', bg2:'#27ae60', tc:'#ffffff' },
  { id:'easter',       label:'Easter',                 emoji:'🐣', cat:'holiday',  bg1:'#9b59b6', bg2:'#f1c40f', tc:'#ffffff' },
  { id:'halloween',    label:'Halloween',              emoji:'🎃', cat:'holiday',  bg1:'#e67e22', bg2:'#1a1a1a', tc:'#ffd900' },
  { id:'thanksgiving', label:'Thanksgiving',           emoji:'🦃', cat:'holiday',  bg1:'#c0392b', bg2:'#e67e22', tc:'#ffffff' },
  { id:'fourth_july',  label:'4th of July',            emoji:'🎆', cat:'holiday',  bg1:'#c0392b', bg2:'#1a3a7a', tc:'#ffffff' },
  { id:'new_year',     label:"New Year's",             emoji:'🥂', cat:'holiday',  bg1:'#1a1a2e', bg2:'#16213e', tc:'#f1c40f' },
  { id:'st_patricks',  label:"St. Patrick's Day",      emoji:'🍀', cat:'holiday',  bg1:'#27ae60', bg2:'#1a5e3a', tc:'#ffffff' },
  // Disney
  { id:'mickey',       label:'Mickey Mouse',           emoji:'🐭', cat:'disney',   bg1:'#c0392b', bg2:'#1a1a1a', tc:'#f1c40f' },
  { id:'minnie',       label:'Minnie Mouse',           emoji:'🎀', cat:'disney',   bg1:'#ff4081', bg2:'#c62828', tc:'#ffffff' },
  { id:'stitch',       label:'Stitch',                 emoji:'💙', cat:'disney',   bg1:'#1a5276', bg2:'#2980b9', tc:'#5dd9ea' },
  { id:'frozen',       label:'Frozen / Elsa',          emoji:'❄️', cat:'disney',   bg1:'#1a8ccb', bg2:'#005070', tc:'#e0f7fa' },
  { id:'moana',        label:'Moana',                  emoji:'🌺', cat:'disney',   bg1:'#00a8c8', bg2:'#e67e22', tc:'#ffffff' },
  { id:'nemo',         label:'Finding Nemo',           emoji:'🐠', cat:'disney',   bg1:'#e67e22', bg2:'#1a5276', tc:'#ffffff' },
  { id:'simba',        label:'The Lion King',          emoji:'🦁', cat:'disney',   bg1:'#e67e22', bg2:'#8a4000', tc:'#f1c40f' },
  { id:'ariel',        label:'The Little Mermaid',     emoji:'🧜',  cat:'disney',   bg1:'#00a8c8', bg2:'#9b59b6', tc:'#ffffff' },
  { id:'pooh',         label:'Winnie the Pooh',        emoji:'🍯', cat:'disney',   bg1:'#f1c40f', bg2:'#e67e22', tc:'#5a4000' },
  { id:'tinkerbell',   label:'Tinkerbell',             emoji:'✨', cat:'disney',   bg1:'#27ae60', bg2:'#1a3a0a', tc:'#f1c40f' },
  { id:'woody',        label:'Toy Story',              emoji:'🤠', cat:'disney',   bg1:'#c0392b', bg2:'#1a3a7a', tc:'#f1c40f' },
  { id:'bambi',        label:'Bambi',                  emoji:'🦌', cat:'disney',   bg1:'#27ae60', bg2:'#8a6000', tc:'#ffffff' },
];

const AMOUNTS = [100, 150, 200, 300, 500];
const CATS = [
  { key: 'coastal', label: '🏖️ Coastal' },
  { key: 'holiday', label: '🎉 Holidays' },
  { key: 'disney',  label: '✨ Disney'  },
] as const;

function TemplateCard({ t, selected, onSelect }: { t: TemplateDef; selected: boolean; onSelect: () => void }) {
  return (
    <button
      type="button"
      onClick={onSelect}
      style={{
        position: 'relative',
        background: `linear-gradient(135deg, ${t.bg1} 0%, ${t.bg2} 100%)`,
        border: selected ? `3px solid #fff` : '3px solid transparent',
        borderRadius: 14,
        padding: '14px 8px 10px',
        cursor: 'pointer',
        textAlign: 'center',
        outline: selected ? '3px solid var(--teal)' : 'none',
        outlineOffset: 2,
        transition: 'transform .15s, box-shadow .15s',
        boxShadow: selected ? '0 4px 20px rgba(0,0,0,.22)' : '0 2px 8px rgba(0,0,0,.10)',
        transform: selected ? 'scale(1.04)' : 'scale(1)',
        minWidth: 90,
        flex: '0 0 auto',
      }}
    >
      {selected && (
        <span style={{
          position: 'absolute', top: 6, right: 6,
          background: 'var(--teal)', borderRadius: '50%',
          width: 20, height: 20, display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Check size={12} color="#fff" strokeWidth={3} />
        </span>
      )}
      <div style={{ fontSize: 32, lineHeight: 1, marginBottom: 6 }}>{t.emoji}</div>
      <div style={{ fontSize: 11, fontWeight: 700, color: t.tc, lineHeight: 1.2, opacity: .9 }}>{t.label}</div>
    </button>
  );
}

function GiftCardPreview({ t, amount, toName, fromName, message }: {
  t: TemplateDef; amount: number; toName: string; fromName: string; message: string;
}) {
  return (
    <div style={{
      borderRadius: 20,
      overflow: 'hidden',
      boxShadow: '0 12px 48px rgba(0,0,0,.18)',
      maxWidth: 400,
      margin: '0 auto',
    }}>
      {/* Card header */}
      <div style={{
        background: `linear-gradient(135deg, ${t.bg1} 0%, ${t.bg2} 100%)`,
        padding: '32px 28px 24px',
        textAlign: 'center',
        position: 'relative',
      }}>
        <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 5,
          background: `linear-gradient(90deg,${t.bg1},${t.tc}44,${t.bg2})` }} />
        <div style={{ fontSize: 56, lineHeight: 1, marginBottom: 10 }}>{t.emoji}</div>
        <div style={{ fontSize: 10, letterSpacing: 3, fontWeight: 800, textTransform: 'uppercase',
          color: t.tc, opacity: .7, marginBottom: 6 }}>Coastal Haven · {t.label}</div>
        <div style={{ fontSize: 36, fontFamily: 'Georgia, serif', fontWeight: 700,
          color: t.tc, margin: 0 }}>${amount}</div>
        <div style={{ fontSize: 12, color: t.tc, opacity: .75, marginTop: 4 }}>Beach Gift Card</div>
      </div>
      {/* Card body */}
      <div style={{ background: '#fff', padding: '20px 24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 10 }}>
          <div>
            <div style={{ color: '#8a9eaa', fontSize: 10, fontWeight: 700, letterSpacing: 1, textTransform: 'uppercase', marginBottom: 3 }}>To</div>
            <div style={{ fontWeight: 700, color: '#1a3840' }}>{toName || 'Recipient Name'}</div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div style={{ color: '#8a9eaa', fontSize: 10, fontWeight: 700, letterSpacing: 1, textTransform: 'uppercase', marginBottom: 3 }}>From</div>
            <div style={{ fontWeight: 700, color: '#1a3840' }}>{fromName || 'Your Name'}</div>
          </div>
        </div>
        {message && (
          <div style={{ background: '#f8fbfc', borderRadius: 10, padding: '10px 14px',
            fontStyle: 'italic', fontSize: 13, color: '#4a7080', borderLeft: `3px solid ${t.bg1}`,
            marginBottom: 10, lineHeight: 1.6 }}>
            &ldquo;{message}&rdquo;
          </div>
        )}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          borderTop: '1px solid #e8f2f5', paddingTop: 10, fontSize: 11, color: '#8a9eaa' }}>
          <span>BEACH-XXXX-XXXX</span>
          <span>Valid 1 year</span>
        </div>
      </div>
    </div>
  );
}

export default function GiftCards() {
  const [sp] = useSearchParams();
  const isSuccess = sp.get('success') === '1';

  const [activeCat, setActiveCat] = useState<'coastal' | 'holiday' | 'disney'>('coastal');
  const [templateId, setTemplateId] = useState('beach');
  const [amount, setAmount] = useState(200);
  const [custom, setCustom] = useState('');
  const [useCustom, setUseCustom] = useState(false);
  const [recipientName, setRecipientName] = useState('');
  const [recipientEmail, setRecipientEmail] = useState('');
  const [buyerName, setBuyerName] = useState('');
  const [buyerEmail, setBuyerEmail] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState('');

  const faceValue = useCustom ? (parseFloat(custom) || 0) : amount;
  const selectedTemplate = TEMPLATES.find(t => t.id === templateId) || TEMPLATES[0];
  const visibleTemplates = TEMPLATES.filter(t => t.cat === activeCat);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr('');
    if (faceValue < 25) { setErr('Minimum gift card value is $25.'); return; }
    if (!buyerName.trim() || !buyerEmail.trim() || !recipientName.trim() || !recipientEmail.trim()) {
      setErr('Please fill in all required fields.'); return;
    }
    setLoading(true);
    try {
      const r = await api<{ url: string }>('/api/gift-cards/purchase', {
        method: 'POST',
        body: JSON.stringify({
          face_value: faceValue,
          buyer_name: buyerName.trim(),
          buyer_email: buyerEmail.trim(),
          recipient_name: recipientName.trim(),
          recipient_email: recipientEmail.trim(),
          message: message.trim(),
          template: templateId,
        }),
      });
      location.href = r.url;
    } catch (e: any) {
      setErr(e?.message || 'Something went wrong. Please try again.');
      setLoading(false);
    }
  };

  if (isSuccess) return <>
    <SEOMeta title="Gift Card Sent — Coastal Haven" description="" canonical="/gift-cards" noindex />
    <Header />
    <main className="confirmation-page">
      <div className="confirmation-card">
        <div className="confirmation-check" style={{ fontSize: 56 }}>{selectedTemplate.emoji}</div>
        <h1>Gift card sent!</h1>
        <p className="confirmation-sub">The recipient will receive their beautifully themed gift card by email shortly. Thank you for the thoughtful gift!</p>
        <div className="confirmation-actions">
          <a className="btn" href="/gift-cards">Send another</a>
          <a className="btn light" href="/">Back to home</a>
        </div>
      </div>
    </main>
    <Footer />
  </>;

  return <>
    <SEOMeta
      title="Beach Gift Cards — Coastal Haven Orange Beach"
      description="Give the gift of a Gulf Coast getaway. Choose a holiday or Disney theme, pick an amount, and send a beautiful gift card instantly."
      canonical="/gift-cards"
    />
    <Header />
    <main>
      {/* Hero */}
      <section className="page-hero page-hero-sand">
        <div className="eyebrow dark">GIVE THE GIFT OF THE BEACH</div>
        <h1>Coastal Haven Gift Cards</h1>
        <p>Pick a theme, choose an amount, and send someone the perfect Gulf Coast getaway.</p>
      </section>

      <section className="section">
        <div style={{ maxWidth: 760, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 28 }}>

          <form onSubmit={submit} style={{ display: 'contents' }}>

            {/* ── Step 1: Template ── */}
            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20, marginBottom: 16 }}>
                <Gift size={18} style={{ verticalAlign: 'middle', marginRight: 8 }} />
                Choose a theme
              </h2>

              {/* Category tabs */}
              <div style={{ display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
                {CATS.map(c => (
                  <button key={c.key} type="button"
                    onClick={() => {
                      setActiveCat(c.key);
                      const first = TEMPLATES.find(t => t.cat === c.key);
                      if (first) setTemplateId(first.id);
                    }}
                    style={{
                      padding: '8px 18px', borderRadius: 50, fontSize: 14, fontWeight: 600,
                      border: '2px solid var(--teal)', cursor: 'pointer',
                      background: activeCat === c.key ? 'var(--teal)' : '#fff',
                      color: activeCat === c.key ? '#fff' : 'var(--teal)',
                    }}>
                    {c.label}
                  </button>
                ))}
              </div>

              {/* Template grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(100px, 1fr))', gap: 10 }}>
                {visibleTemplates.map(t => (
                  <TemplateCard key={t.id} t={t} selected={templateId === t.id} onSelect={() => setTemplateId(t.id)} />
                ))}
              </div>
            </div>

            {/* ── Step 2: Amount ── */}
            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20, marginBottom: 16 }}>Choose an amount</h2>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 14 }}>
                {AMOUNTS.map(a => (
                  <button key={a} type="button"
                    onClick={() => { setAmount(a); setUseCustom(false); }}
                    className="btn"
                    style={{
                      background: !useCustom && amount === a ? 'var(--teal)' : 'white',
                      color: !useCustom && amount === a ? 'white' : 'var(--teal)',
                      border: '2px solid var(--teal)', padding: '10px 22px', fontSize: 15,
                    }}>
                    ${a}
                  </button>
                ))}
                <button type="button"
                  onClick={() => setUseCustom(true)}
                  className="btn"
                  style={{
                    background: useCustom ? 'var(--teal)' : 'white',
                    color: useCustom ? 'white' : 'var(--teal)',
                    border: '2px solid var(--teal)', padding: '10px 22px', fontSize: 15,
                  }}>
                  Custom
                </button>
              </div>
              {useCustom && (
                <label>Custom amount ($)
                  <input type="number" min={25} max={5000} value={custom}
                    onChange={e => setCustom(e.target.value)} placeholder="e.g. 250" style={{ maxWidth: 200 }} />
                </label>
              )}
              <div style={{ marginTop: 10, padding: '12px 18px', background: '#e6f6f8', borderRadius: 10, fontSize: 15 }}>
                Gift card value: <strong>${faceValue > 0 ? faceValue.toFixed(0) : '—'}</strong>
              </div>
            </div>

            {/* ── Step 3: To / From ── */}
            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20, marginBottom: 16 }}>Recipient &amp; sender details</h2>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0 20px' }}>
                <div>
                  <h3 style={{ fontSize: 14, fontWeight: 700, color: 'var(--teal)', margin: '0 0 10px',
                    letterSpacing: 1, textTransform: 'uppercase' }}>To (recipient)</h3>
                  <label>Name <span style={{ color: 'var(--coral)' }}>*</span>
                    <input type="text" value={recipientName} onChange={e => setRecipientName(e.target.value)}
                      placeholder="Jane Smith" required />
                  </label>
                  <label style={{ marginTop: 10 }}>Email <span style={{ color: 'var(--coral)' }}>*</span>
                    <input type="email" value={recipientEmail} onChange={e => setRecipientEmail(e.target.value)}
                      placeholder="jane@example.com" required />
                  </label>
                </div>

                <div>
                  <h3 style={{ fontSize: 14, fontWeight: 700, color: '#6a9eaa', margin: '0 0 10px',
                    letterSpacing: 1, textTransform: 'uppercase' }}>From (you)</h3>
                  <label>Name <span style={{ color: 'var(--coral)' }}>*</span>
                    <input type="text" value={buyerName} onChange={e => setBuyerName(e.target.value)}
                      placeholder="Your name" required />
                  </label>
                  <label style={{ marginTop: 10 }}>Email <span style={{ color: 'var(--coral)' }}>*</span>
                    <input type="email" value={buyerEmail} onChange={e => setBuyerEmail(e.target.value)}
                      placeholder="your@email.com" required />
                    <span style={{ fontSize: 11, color: 'var(--muted)', marginTop: 3, display: 'block' }}>
                      You'll get a confirmation here.
                    </span>
                  </label>
                </div>
              </div>

              <label style={{ marginTop: 16 }}>
                Personal message <span style={{ fontWeight: 400, color: 'var(--muted)', fontSize: 12 }}>(optional)</span>
                <textarea value={message} onChange={e => setMessage(e.target.value)}
                  placeholder={`Happy ${selectedTemplate.label}! Enjoy your beach getaway 🌊`} rows={3} />
              </label>
            </div>

            {/* ── Preview ── */}
            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20, marginBottom: 20 }}>Preview</h2>
              <GiftCardPreview
                t={selectedTemplate}
                amount={faceValue > 0 ? faceValue : 0}
                toName={recipientName}
                fromName={buyerName}
                message={message}
              />
            </div>

            {err && <p className="error">{err}</p>}

            <button type="submit" className="btn wide" disabled={loading || faceValue < 25}
              style={{ fontSize: 16, padding: '16px' }}>
              {loading ? 'Redirecting to payment…'
                : `${selectedTemplate.emoji}  Pay $${faceValue > 0 ? faceValue.toFixed(0) : '—'} — Send Gift Card`}
            </button>

            <p style={{ textAlign: 'center', fontSize: 12, color: 'var(--muted)', marginTop: -16 }}>
              Secure payment via Stripe · Valid 1 year · No refunds on gift cards
            </p>

          </form>
        </div>
      </section>
    </main>
    <Footer />
  </>;
}
