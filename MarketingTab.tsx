import { useState, useEffect } from 'react';
import { api } from './api';

type Campaign = {
  id: number; name: string; subject: string; headline: string;
  body_html: string; template_key: string; cta_text: string; cta_url: string;
  audience: string; status: string; created_at: string;
  approved_at: string | null; sent_at: string | null; sent_count: number;
};

type HolidayTemplate = {
  key: string; name: string; emoji: string; timing: string;
  subject: string; headline: string;
};

type Spot = {
  id: number; location: string; title: string; body: string;
  cta_text: string; cta_url: string; active: boolean;
  bg_color: string; sort_order: number;
};

const AUDIENCE_LABELS: Record<string, string> = {
  all_guests: 'All guests',
  past_guests: 'Past guests only',
  future_guests: 'Upcoming / future guests',
};

const STATUS_STYLES: Record<string, { bg: string; color: string; label: string }> = {
  draft:            { bg: '#f0f2f4', color: '#556',    label: 'Draft' },
  pending_approval: { bg: '#fff3e0', color: '#b05000', label: 'Waiting for approval' },
  sent:             { bg: '#edfaf3', color: '#1a7a4e', label: 'Sent' },
  failed:           { bg: '#fdf0f0', color: '#c0392b', label: 'Failed' },
};

function StatusBadge({ status }: { status: string }) {
  const s = STATUS_STYLES[status] || STATUS_STYLES.draft;
  return (
    <span style={{ background: s.bg, color: s.color, borderRadius: 6, padding: '3px 10px', fontSize: 11, fontWeight: 700 }}>
      {s.label}
    </span>
  );
}

const EMPTY_CAMPAIGN = {
  name: '', subject: '', headline: '', body_html: '',
  template_key: 'custom', cta_text: 'Book Now →',
  cta_url: 'https://orangebeachstay.com/book', audience: 'all_guests',
};

const EMPTY_SPOT = {
  location: 'home_banner', title: '', body: '', cta_text: '',
  cta_url: '', active: true, bg_color: '#e6f6f8', sort_order: 0,
};

type Section = 'campaigns' | 'templates' | 'spots';

export function MarketingTab({ headers }: { headers: () => Record<string, string> }) {
  const [section, setSection] = useState<Section>('campaigns');
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [templates, setTemplates] = useState<HolidayTemplate[]>([]);
  const [spots, setSpots] = useState<Spot[]>([]);
  const [audienceCount, setAudienceCount] = useState<Record<string, number>>({});

  const [showCampaignForm, setShowCampaignForm] = useState(false);
  const [editingCampaign, setEditingCampaign] = useState<Campaign | null>(null);
  const [campaignForm, setCampaignForm] = useState(EMPTY_CAMPAIGN);
  const [savingCampaign, setSavingCampaign] = useState(false);

  const [showSpotForm, setShowSpotForm] = useState(false);
  const [editingSpot, setEditingSpot] = useState<Spot | null>(null);
  const [spotForm, setSpotForm] = useState(EMPTY_SPOT);
  const [savingSpot, setSavingSpot] = useState(false);

  const [requestingApproval, setRequestingApproval] = useState<number | null>(null);
  const [approvalMsg, setApprovalMsg] = useState<Record<number, string>>({});

  useEffect(() => {
    loadCampaigns();
    loadTemplates();
    loadSpots();
    const audiences = ['all_guests', 'past_guests', 'future_guests'];
    Promise.all(
      audiences.map(a =>
        api<{ count: number }>(`/api/admin/marketing/audience-count?audience=${a}`, { headers: headers() })
          .then(r => [a, r.count] as [string, number])
          .catch(() => [a, 0] as [string, number])
      )
    ).then(pairs => {
      const map: Record<string, number> = {};
      for (const [k, v] of pairs) map[k] = v;
      setAudienceCount(map);
    });
  }, []);

  function loadCampaigns() {
    api<Campaign[]>('/api/admin/marketing/db-campaigns', { headers: headers() })
      .then(setCampaigns).catch(() => {});
  }
  function loadTemplates() {
    api<HolidayTemplate[]>('/api/admin/marketing/holiday-templates', { headers: headers() })
      .then(setTemplates).catch(() => {});
  }
  function loadSpots() {
    api<Spot[]>('/api/admin/marketing/spots', { headers: headers() })
      .then(setSpots).catch(() => {});
  }

  function openNewCampaign() {
    setEditingCampaign(null);
    setCampaignForm(EMPTY_CAMPAIGN);
    setShowCampaignForm(true);
  }
  function openEditCampaign(c: Campaign) {
    setEditingCampaign(c);
    setCampaignForm({ name: c.name, subject: c.subject, headline: c.headline,
      body_html: c.body_html, template_key: c.template_key, cta_text: c.cta_text,
      cta_url: c.cta_url, audience: c.audience });
    setShowCampaignForm(true);
  }

  async function useHolidayTemplate(key: string) {
    try {
      const tpl = await api<HolidayTemplate & { body_html: string }>(
        `/api/admin/marketing/holiday-template/${key}`, { headers: headers() }
      );
      setCampaignForm({
        name: tpl.name, subject: tpl.subject, headline: tpl.headline,
        body_html: (tpl as any).body_html || '', template_key: key,
        cta_text: 'Book Now →', cta_url: 'https://orangebeachstay.com/book',
        audience: 'all_guests',
      });
      setEditingCampaign(null);
      setShowCampaignForm(true);
      setSection('campaigns');
    } catch { /**/ }
  }

  async function saveCampaign() {
    if (!campaignForm.name || !campaignForm.subject) return;
    setSavingCampaign(true);
    try {
      const url = editingCampaign
        ? `/api/admin/marketing/db-campaigns/${editingCampaign.id}`
        : '/api/admin/marketing/db-campaigns';
      await api(url, { method: editingCampaign ? 'PUT' : 'POST', headers: headers(), body: JSON.stringify(campaignForm) });
      setShowCampaignForm(false);
      loadCampaigns();
    } finally {
      setSavingCampaign(false);
    }
  }

  async function deleteCampaign(id: number) {
    if (!confirm('Delete this campaign? This cannot be undone.')) return;
    await api(`/api/admin/marketing/db-campaigns/${id}`, { method: 'DELETE', headers: headers() });
    loadCampaigns();
  }

  async function requestApproval(id: number) {
    setRequestingApproval(id);
    setApprovalMsg(m => ({ ...m, [id]: '' }));
    try {
      const r = await api<{ ok: boolean; sent_to: string; audience_count: number }>(
        `/api/admin/marketing/db-campaigns/${id}/request-approval`,
        { method: 'POST', headers: headers() }
      );
      setApprovalMsg(m => ({ ...m, [id]: `✓ Approval email sent to ${r.sent_to} for ${r.audience_count} recipients` }));
      loadCampaigns();
    } catch (e: any) {
      setApprovalMsg(m => ({ ...m, [id]: `✗ ${e?.message || 'Failed to send approval email'}` }));
    } finally {
      setRequestingApproval(null);
    }
  }

  function openNewSpot() { setEditingSpot(null); setSpotForm(EMPTY_SPOT); setShowSpotForm(true); }
  function openEditSpot(s: Spot) {
    setEditingSpot(s);
    setSpotForm({ location: s.location, title: s.title, body: s.body,
      cta_text: s.cta_text, cta_url: s.cta_url, active: s.active,
      bg_color: s.bg_color, sort_order: s.sort_order });
    setShowSpotForm(true);
  }

  async function saveSpot() {
    if (!spotForm.title) return;
    setSavingSpot(true);
    try {
      const url = editingSpot ? `/api/admin/marketing/spots/${editingSpot.id}` : '/api/admin/marketing/spots';
      await api(url, { method: editingSpot ? 'PUT' : 'POST', headers: headers(), body: JSON.stringify(spotForm) });
      setShowSpotForm(false);
      loadSpots();
    } finally {
      setSavingSpot(false);
    }
  }

  async function toggleSpot(s: Spot) {
    await api(`/api/admin/marketing/spots/${s.id}`, { method: 'PUT', headers: headers(),
      body: JSON.stringify({ location: s.location, title: s.title, body: s.body, cta_text: s.cta_text,
        cta_url: s.cta_url, active: !s.active, bg_color: s.bg_color, sort_order: s.sort_order }) });
    loadSpots();
  }

  async function deleteSpot(id: number) {
    if (!confirm('Delete this spot?')) return;
    await api(`/api/admin/marketing/spots/${id}`, { method: 'DELETE', headers: headers() });
    loadSpots();
  }

  const inp = (label: string, key: keyof typeof campaignForm, type = 'text') => (
    <div key={key}>
      <label style={lbl}>{label}</label>
      <input type={type} value={campaignForm[key] as string}
        onChange={e => setCampaignForm(f => ({ ...f, [key]: e.target.value }))}
        style={inputStyle} />
    </div>
  );

  const lbl: React.CSSProperties = { display: 'block', fontSize: 12, fontWeight: 700, color: '#0a4f5e', marginBottom: 4 };
  const inputStyle: React.CSSProperties = { width: '100%', padding: '9px 12px', borderRadius: 8, border: '1.5px solid #c8dde4', fontSize: 14, boxSizing: 'border-box' };
  const btn = (label: string, onClick: () => void, primary = false, disabled = false) => (
    <button onClick={onClick} disabled={disabled}
      style={{ padding: '8px 18px', background: primary ? '#0a4f5e' : '#f0f2f4', color: primary ? '#fff' : '#445',
        border: 'none', borderRadius: 9, fontSize: 14, fontWeight: primary ? 700 : 500, cursor: 'pointer' }}>
      {label}
    </button>
  );

  const secBtn = (key: Section, label: string) => (
    <button key={key} onClick={() => setSection(key)}
      style={{ padding: '8px 20px', borderRadius: 8, border: 'none', cursor: 'pointer', fontSize: 14,
        fontWeight: section === key ? 800 : 500,
        background: section === key ? '#0a4f5e' : '#f0f5f7',
        color: section === key ? '#fff' : '#445' }}>
      {label}
    </button>
  );

  return (
    <div style={{ padding: 24, maxWidth: 960, margin: '0 auto' }}>

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 20, gap: 16 }}>
        <div>
          <h2 style={{ margin: 0, color: '#0a4f5e', fontSize: 22, fontWeight: 800 }}>Marketing Suite</h2>
          <p style={{ margin: '4px 0 0', color: '#666', fontSize: 13 }}>
            All bulk emails go through an email approval step — you review and click approve before anything sends.
          </p>
        </div>
        <div style={{ background: '#e6f6f8', border: '1px solid #a8d8e4', borderRadius: 10, padding: '8px 16px', fontSize: 12, color: '#0a4f5e', fontWeight: 700, whiteSpace: 'nowrap' }}>
          {audienceCount['all_guests'] ?? '…'} guests with email
        </div>
      </div>

      {/* Section tabs */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 24 }}>
        {secBtn('campaigns', '✉ Campaigns')}
        {secBtn('templates', '🎄 Holiday Templates')}
        {secBtn('spots', '📌 UI Spots')}
      </div>

      {/* ───── CAMPAIGNS ───── */}
      {section === 'campaigns' && (
        <>
          <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 16 }}>
            <button onClick={openNewCampaign}
              style={{ padding: '9px 20px', background: '#0a4f5e', color: '#fff', border: 'none', borderRadius: 10, fontSize: 14, fontWeight: 700, cursor: 'pointer' }}>
              + New Campaign
            </button>
          </div>

          {showCampaignForm && (
            <div style={{ background: '#f4fafb', border: '1.5px solid #c0e4ec', borderRadius: 16, padding: 24, marginBottom: 24 }}>
              <h3 style={{ margin: '0 0 20px', color: '#0a4f5e' }}>
                {editingCampaign ? 'Edit Campaign' : 'New Campaign'}
              </h3>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
                {inp('Campaign Name *', 'name')}
                {inp('Subject Line *', 'subject')}
                {inp('Email Headline', 'headline')}
                {inp('CTA Button Text', 'cta_text')}
                {inp('CTA URL', 'cta_url')}
                <div>
                  <label style={lbl}>Audience</label>
                  <select value={campaignForm.audience}
                    onChange={e => setCampaignForm(f => ({ ...f, audience: e.target.value }))}
                    style={{ ...inputStyle }}>
                    {Object.entries(AUDIENCE_LABELS).map(([k, v]) => (
                      <option key={k} value={k}>{v} ({audienceCount[k] ?? '…'})</option>
                    ))}
                  </select>
                </div>
              </div>
              <div style={{ marginTop: 14 }}>
                <label style={lbl}>Email Body HTML (use &lt;p&gt;, &lt;ul&gt;, &lt;strong&gt;, etc.)</label>
                <textarea value={campaignForm.body_html} rows={8}
                  onChange={e => setCampaignForm(f => ({ ...f, body_html: e.target.value }))}
                  style={{ ...inputStyle, fontFamily: 'monospace', fontSize: 13, resize: 'vertical' }} />
              </div>
              <div style={{ display: 'flex', gap: 10, marginTop: 16 }}>
                {btn(savingCampaign ? 'Saving…' : editingCampaign ? 'Save Changes' : 'Create Campaign',
                  saveCampaign, true, savingCampaign || !campaignForm.name || !campaignForm.subject)}
                {btn('Cancel', () => setShowCampaignForm(false))}
              </div>
            </div>
          )}

          {campaigns.length === 0 && !showCampaignForm ? (
            <div style={{ textAlign: 'center', padding: 40, color: '#888', fontSize: 15 }}>
              No campaigns yet — create one above, or start from a Holiday Template.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {campaigns.map(c => (
                <div key={c.id} style={{ background: '#fff', border: '1.5px solid #d4e8ef', borderRadius: 14, padding: '20px 22px', boxShadow: '0 2px 10px rgba(10,79,94,.06)' }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12, marginBottom: 10 }}>
                    <div style={{ flex: 1 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 5, flexWrap: 'wrap' }}>
                        <span style={{ fontWeight: 800, fontSize: 15, color: '#0a4f5e' }}>{c.name}</span>
                        <StatusBadge status={c.status} />
                        {c.template_key !== 'custom' && (
                          <span style={{ fontSize: 11, color: '#7aabb4', background: '#f0fafb', border: '1px solid #c8e8f0', borderRadius: 5, padding: '2px 8px' }}>
                            {c.template_key.replace(/_/g, ' ')}
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: 13, color: '#555', marginBottom: 3 }}>
                        <strong>Subject:</strong> {c.subject}
                      </div>
                      <div style={{ fontSize: 12, color: '#777' }}>
                        {AUDIENCE_LABELS[c.audience] || c.audience}
                        {' · '}Created {new Date(c.created_at).toLocaleDateString()}
                        {c.sent_at && ` · Sent ${new Date(c.sent_at).toLocaleDateString()} to ${c.sent_count} recipients`}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                    {c.status !== 'sent' && (
                      <>
                        <button onClick={() => openEditCampaign(c)}
                          style={{ padding: '6px 14px', borderRadius: 8, border: '1px solid #c8dde4', background: '#f4fafb', color: '#0a4f5e', fontSize: 12, fontWeight: 700, cursor: 'pointer' }}>
                          ✏️ Edit
                        </button>
                        <button disabled={requestingApproval === c.id} onClick={() => requestApproval(c.id)}
                          style={{ padding: '6px 16px', borderRadius: 8, border: 'none', fontSize: 12, fontWeight: 800, cursor: 'pointer',
                            background: c.status === 'pending_approval' ? '#fff3e0' : '#0a4f5e',
                            color: c.status === 'pending_approval' ? '#b05000' : '#fff' }}>
                          {requestingApproval === c.id ? 'Sending…'
                            : c.status === 'pending_approval' ? '📧 Resend Approval Email'
                            : '📧 Request Approval & Send'}
                        </button>
                      </>
                    )}
                    <button onClick={() => deleteCampaign(c.id)}
                      style={{ padding: '6px 12px', borderRadius: 8, border: '1px solid #f5c0c0', background: '#fff5f5', color: '#c0392b', fontSize: 12, fontWeight: 700, cursor: 'pointer' }}>
                      🗑
                    </button>
                    {approvalMsg[c.id] && (
                      <span style={{ fontSize: 12, fontWeight: 700, flex: '1 0 100%', marginTop: 4,
                        color: approvalMsg[c.id].startsWith('✓') ? '#1a7a4e' : '#c0392b' }}>
                        {approvalMsg[c.id]}
                      </span>
                    )}
                  </div>

                  {c.status === 'pending_approval' && (
                    <div style={{ marginTop: 10, background: '#fff8e6', border: '1px solid #f5d890', borderRadius: 8, padding: '8px 14px', fontSize: 12, color: '#7a5500' }}>
                      ⏳ Waiting for you to click the approve button in the email sent to your inbox. No guest emails sent yet.
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* ───── HOLIDAY TEMPLATES ───── */}
      {section === 'templates' && (
        <>
          <p style={{ color: '#666', fontSize: 14, marginBottom: 20 }}>
            Pre-written, beachy campaigns for every major holiday. Click <strong>Use Template</strong> to pre-fill a new campaign — you can still edit everything before requesting approval.
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: 16 }}>
            {templates.map(t => (
              <div key={t.key} style={{ background: '#fff', border: '1.5px solid #d4e8ef', borderRadius: 14, padding: 20, boxShadow: '0 2px 10px rgba(10,79,94,.05)' }}>
                <div style={{ fontSize: 36, marginBottom: 10, lineHeight: 1 }}>{t.emoji}</div>
                <div style={{ fontWeight: 800, fontSize: 15, color: '#0a4f5e', marginBottom: 4 }}>{t.name}</div>
                <div style={{ fontSize: 12, color: '#888', marginBottom: 10 }}>{t.timing}</div>
                <div style={{ fontSize: 12, color: '#556', marginBottom: 16, lineHeight: 1.5, fontStyle: 'italic' }}>
                  "{t.subject}"
                </div>
                <button onClick={() => useHolidayTemplate(t.key)}
                  style={{ width: '100%', padding: 9, background: '#0a4f5e', color: '#fff', border: 'none', borderRadius: 9, fontSize: 13, fontWeight: 700, cursor: 'pointer' }}>
                  Use Template →
                </button>
              </div>
            ))}
          </div>
        </>
      )}

      {/* ───── UI SPOTS ───── */}
      {section === 'spots' && (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, marginBottom: 16 }}>
            <p style={{ color: '#666', fontSize: 14, margin: 0 }}>
              Marketing spots appear as banners on the website's home page. Great for seasonal promos, holiday messages, or booking nudges.
            </p>
            <button onClick={openNewSpot}
              style={{ flexShrink: 0, padding: '9px 20px', background: '#0a4f5e', color: '#fff', border: 'none', borderRadius: 10, fontSize: 14, fontWeight: 700, cursor: 'pointer' }}>
              + New Spot
            </button>
          </div>

          {showSpotForm && (
            <div style={{ background: '#f4fafb', border: '1.5px solid #c0e4ec', borderRadius: 16, padding: 24, marginBottom: 20 }}>
              <h3 style={{ margin: '0 0 18px', color: '#0a4f5e' }}>{editingSpot ? 'Edit Spot' : 'New Spot'}</h3>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
                {(['title', 'cta_text', 'cta_url'] as const).map(key => (
                  <div key={key}>
                    <label style={lbl}>{key === 'cta_text' ? 'CTA Button Text' : key === 'cta_url' ? 'CTA URL' : 'Title *'}</label>
                    <input type="text" value={spotForm[key] as string}
                      onChange={e => setSpotForm(f => ({ ...f, [key]: e.target.value }))}
                      style={inputStyle} />
                  </div>
                ))}
                <div>
                  <label style={lbl}>Location</label>
                  <select value={spotForm.location}
                    onChange={e => setSpotForm(f => ({ ...f, location: e.target.value }))}
                    style={{ ...inputStyle }}>
                    <option value="home_banner">Home — banner</option>
                    <option value="home_below_hero">Home — below hero</option>
                    <option value="book_page">Book page</option>
                  </select>
                </div>
                <div>
                  <label style={lbl}>Background Color</label>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    <input type="color" value={spotForm.bg_color}
                      onChange={e => setSpotForm(f => ({ ...f, bg_color: e.target.value }))}
                      style={{ width: 44, height: 38, borderRadius: 6, border: '1.5px solid #c8dde4', cursor: 'pointer', padding: 2 }} />
                    <input type="text" value={spotForm.bg_color}
                      onChange={e => setSpotForm(f => ({ ...f, bg_color: e.target.value }))}
                      style={{ ...inputStyle, flex: 1 }} />
                  </div>
                </div>
                <div>
                  <label style={lbl}>Sort Order</label>
                  <input type="number" value={spotForm.sort_order}
                    onChange={e => setSpotForm(f => ({ ...f, sort_order: parseInt(e.target.value) || 0 }))}
                    style={inputStyle} />
                </div>
              </div>
              <div style={{ marginTop: 14 }}>
                <label style={lbl}>Body Text</label>
                <textarea value={spotForm.body} rows={3}
                  onChange={e => setSpotForm(f => ({ ...f, body: e.target.value }))}
                  style={{ ...inputStyle, resize: 'vertical' }} />
              </div>
              <div style={{ marginTop: 12 }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14, cursor: 'pointer' }}>
                  <input type="checkbox" checked={spotForm.active}
                    onChange={e => setSpotForm(f => ({ ...f, active: e.target.checked }))} />
                  Active (visible on website)
                </label>
              </div>
              <div style={{ display: 'flex', gap: 10, marginTop: 16 }}>
                {btn(savingSpot ? 'Saving…' : editingSpot ? 'Save Changes' : 'Create Spot',
                  saveSpot, true, savingSpot || !spotForm.title)}
                {btn('Cancel', () => setShowSpotForm(false))}
              </div>
            </div>
          )}

          {spots.length === 0 && !showSpotForm ? (
            <div style={{ textAlign: 'center', padding: 40, color: '#888', fontSize: 15 }}>
              No marketing spots yet. Create one to show promotions on the homepage.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {spots.map(s => (
                <div key={s.id} style={{ background: s.active ? '#fff' : '#f9f9f9', border: `1.5px solid ${s.active ? '#d4e8ef' : '#e8e8e8'}`, borderRadius: 12, padding: '16px 18px' }}>
                  {/* Preview */}
                  <div style={{ background: s.bg_color, borderRadius: 10, padding: '12px 16px', marginBottom: 12 }}>
                    <strong style={{ color: '#0a4f5e', fontSize: 15 }}>{s.title}</strong>
                    {s.body && <p style={{ margin: '4px 0 0', color: '#334', fontSize: 13 }}>{s.body}</p>}
                    {s.cta_text && (
                      <span style={{ display: 'inline-block', marginTop: 8, padding: '5px 14px', background: '#0a4f5e', color: '#fff', borderRadius: 6, fontSize: 12, fontWeight: 700 }}>
                        {s.cta_text}
                      </span>
                    )}
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 12, color: '#777' }}>
                    <span style={{ background: s.active ? '#edfaf3' : '#f0f0f0', color: s.active ? '#1a7a4e' : '#888', borderRadius: 5, padding: '2px 8px', fontWeight: 700 }}>
                      {s.active ? 'Active' : 'Hidden'}
                    </span>
                    <span>{s.location.replace(/_/g, ' ')}</span>
                    <div style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
                      <button onClick={() => toggleSpot(s)}
                        style={{ padding: '5px 12px', borderRadius: 7, border: '1px solid #c8dde4', background: '#f4fafb', color: '#0a4f5e', fontSize: 12, fontWeight: 700, cursor: 'pointer' }}>
                        {s.active ? 'Hide' : 'Show'}
                      </button>
                      <button onClick={() => openEditSpot(s)}
                        style={{ padding: '5px 12px', borderRadius: 7, border: '1px solid #c8dde4', background: '#f4fafb', color: '#0a4f5e', fontSize: 12, fontWeight: 700, cursor: 'pointer' }}>
                        Edit
                      </button>
                      <button onClick={() => deleteSpot(s.id)}
                        style={{ padding: '5px 10px', borderRadius: 7, border: '1px solid #f5c0c0', background: '#fff5f5', color: '#c0392b', fontSize: 12, fontWeight: 700, cursor: 'pointer' }}>
                        🗑
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
