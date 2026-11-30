import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import Header from './Header';
import Footer from './Footer';
import SEOMeta from './SEOMeta';
import { api } from './api';

const AMOUNTS = [100, 150, 200, 300, 500];

export default function GiftCards() {
  const [sp] = useSearchParams();
  const isSuccess = sp.get('success') === '1';

  const [amount, setAmount] = useState(200);
  const [custom, setCustom] = useState('');
  const [useCustom, setUseCustom] = useState(false);
  const [buyerName, setBuyerName] = useState('');
  const [buyerEmail, setBuyerEmail] = useState('');
  const [recipientName, setRecipientName] = useState('');
  const [recipientEmail, setRecipientEmail] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState('');

  const faceValue = useCustom ? (parseFloat(custom) || 0) : amount;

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
        body: JSON.stringify({ face_value: faceValue, buyer_name: buyerName.trim(), buyer_email: buyerEmail.trim(), recipient_name: recipientName.trim(), recipient_email: recipientEmail.trim(), message: message.trim() }),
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
        <div className="confirmation-check">🎁</div>
        <h1>Gift card sent!</h1>
        <p className="confirmation-sub">The recipient will receive their code by email shortly. Thank you for the thoughtful gift!</p>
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
      description="Give the gift of a Gulf Coast getaway. Buy a Coastal Haven gift card and let someone choose their perfect beach dates."
      canonical="/gift-cards"
    />
    <Header />
    <main>
      <section className="page-hero page-hero-sand">
        <div className="eyebrow dark">GIVE THE GIFT OF THE BEACH</div>
        <h1>Coastal Haven Gift Cards</h1>
        <p>Give someone a Gulf Coast getaway. They choose the dates — you give the memory.</p>
      </section>

      <section className="section">
        <div style={{ maxWidth: 680, margin: '0 auto' }}>
          <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>

            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20 }}>Choose an amount</h2>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 14 }}>
                {AMOUNTS.map(a => (
                  <button key={a} type="button"
                    onClick={() => { setAmount(a); setUseCustom(false); }}
                    className="btn"
                    style={{ background: !useCustom && amount === a ? 'var(--teal)' : 'white', color: !useCustom && amount === a ? 'white' : 'var(--teal)', border: '2px solid var(--teal)', padding: '10px 22px', fontSize: 15 }}>
                    ${a}
                  </button>
                ))}
                <button type="button"
                  onClick={() => setUseCustom(true)}
                  className="btn"
                  style={{ background: useCustom ? 'var(--teal)' : 'white', color: useCustom ? 'white' : 'var(--teal)', border: '2px solid var(--teal)', padding: '10px 22px', fontSize: 15 }}>
                  Custom
                </button>
              </div>
              {useCustom && (
                <label>Custom amount ($)
                  <input type="number" min={25} max={5000} value={custom} onChange={e => setCustom(e.target.value)} placeholder="e.g. 250" style={{ maxWidth: 200 }} />
                </label>
              )}
              <div style={{ marginTop: 10, padding: '12px 18px', background: '#e6f6f8', borderRadius: 10, fontSize: 15 }}>
                Gift card value: <strong>${faceValue > 0 ? faceValue.toFixed(0) : '—'}</strong>
              </div>
            </div>

            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20 }}>Recipient details</h2>
              <label>Recipient's name <span style={{ color: 'var(--coral)' }}>*</span>
                <input type="text" value={recipientName} onChange={e => setRecipientName(e.target.value)} placeholder="Jane Smith" required />
              </label>
              <label style={{ marginTop: 12 }}>Recipient's email <span style={{ color: 'var(--coral)' }}>*</span>
                <input type="email" value={recipientEmail} onChange={e => setRecipientEmail(e.target.value)} placeholder="jane@example.com" required />
              </label>
              <label style={{ marginTop: 12 }}>Personal message <span style={{ fontWeight: 400, color: 'var(--muted)', fontSize: 12 }}>(optional)</span>
                <textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Happy birthday! Hope you enjoy a beach getaway 🌊" rows={3} />
              </label>
            </div>

            <div className="admin-card" style={{ margin: 0 }}>
              <h2 style={{ marginTop: 0, fontSize: 20 }}>Your details</h2>
              <label>Your name <span style={{ color: 'var(--coral)' }}>*</span>
                <input type="text" value={buyerName} onChange={e => setBuyerName(e.target.value)} placeholder="Your name" required />
              </label>
              <label style={{ marginTop: 12 }}>Your email <span style={{ color: 'var(--coral)' }}>*</span>
                <input type="email" value={buyerEmail} onChange={e => setBuyerEmail(e.target.value)} placeholder="your@email.com" required />
                <span style={{ fontSize: 12, color: 'var(--muted)', marginTop: 4, display: 'block' }}>We'll send you a confirmation here.</span>
              </label>
            </div>

            {err && <p className="error">{err}</p>}

            <button type="submit" className="btn wide" disabled={loading || faceValue < 25} style={{ fontSize: 16, padding: '16px' }}>
              {loading ? 'Redirecting to payment…' : `Pay $${faceValue > 0 ? faceValue.toFixed(0) : '—'} — Send Gift Card`}
            </button>
            <p style={{ textAlign: 'center', fontSize: 12, color: 'var(--muted)' }}>
              Secure payment via Stripe · Gift cards are valid for 1 year · No refunds on gift cards
            </p>
          </form>
        </div>
      </section>
    </main>
    <Footer />
  </>;
}
