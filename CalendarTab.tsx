import { useEffect, useState } from 'react';
import { api } from './api';

const PLATFORM_COLOR: Record<string, string> = {
  airbnb: '#FF5A5F',
  vrbo: '#3D5A80',
  booking: '#003580',
  direct: '#0d5f6b',
};
const PLATFORM_LABEL: Record<string, string> = {
  airbnb: 'Airbnb',
  vrbo: 'VRBO',
  booking: 'Booking.com',
  direct: 'Direct',
};

interface Res {
  id: number;
  platform: string;
  checkin: string;
  checkout: string;
  label: string;
  tooltip: string;
  resUrl?: string;
}

function parseDescription(desc: string): { resUrl?: string; phone4?: string } {
  const urlMatch = desc.match(/Reservation URL:\s*(https?:\/\/\S+)/);
  const phoneMatch = desc.match(/Phone Number \(Last 4 Digits\):\s*(\d+)/);
  return { resUrl: urlMatch?.[1], phone4: phoneMatch?.[1] };
}

function makeLabel(platform: string, _summary: string, phone4?: string): string {
  const base = PLATFORM_LABEL[platform] || platform;
  return phone4 ? `${base} ···${phone4}` : base;
}

function datesInRange(checkin: string, checkout: string): string[] {
  const out: string[] = [];
  const cur = new Date(checkin + 'T00:00:00');
  const end = new Date(checkout + 'T00:00:00');
  while (cur < end) {
    out.push(cur.toISOString().slice(0, 10));
    cur.setDate(cur.getDate() + 1);
  }
  return out;
}

const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const DOWS = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];

export function CalendarTab({ token }: { token: string }) {
  const [all, setAll] = useState<Res[]>([]);
  const [priceMap, setPriceMap] = useState<Record<string, number>>({});
  const today = new Date();
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth());

  useEffect(() => {
    const load = () => api<any>('/api/pms/reservations?all=1', { headers: { Authorization: `Bearer ${token}` } })
      .then(data => {
        const ota: Res[] = (data.ota || []).map((r: any) => {
          const { resUrl, phone4 } = parseDescription(r.raw_description || '');
          const label = makeLabel(r.platform, r.summary || '', phone4);
          const nights = Math.round((new Date(r.checkout + 'T00:00:00').getTime() - new Date(r.checkin + 'T00:00:00').getTime()) / 86400000);
          const tooltip = [
            `${PLATFORM_LABEL[r.platform] || r.platform}`,
            `${r.checkin} → ${r.checkout} (${nights} nights)`,
            phone4 ? `Phone: ···${phone4}` : '',
            resUrl ? `View reservation ↗` : '',
          ].filter(Boolean).join('\n');
          return { id: r.id, platform: r.platform, checkin: r.checkin, checkout: r.checkout, label, tooltip, resUrl };
        });
        const direct: Res[] = (data.direct || []).map((b: any) => {
          const nights = Math.round((new Date(b.checkout + 'T00:00:00').getTime() - new Date(b.checkin + 'T00:00:00').getTime()) / 86400000);
          const label = b.guest_name || b.email || 'Direct guest';
          const tooltip = [
            `Direct booking — #CHV-${String(b.id).padStart(4,'0')}`,
            `${b.guest_name || ''}${b.email ? ' · ' + b.email : ''}`,
            `${b.checkin} → ${b.checkout} (${nights} nights)`,
            b.phone ? `Phone: ${b.phone}` : '',
            `Total: $${b.total?.toFixed(0)}`,
          ].filter(Boolean).join('\n');
          return { id: -b.id, platform: 'direct', checkin: b.checkin, checkout: b.checkout, label, tooltip };
        });
        setAll([...ota, ...direct]);
      })
      .catch(() => {});
    load();
    const id = setInterval(load, 30000);
    return () => clearInterval(id);
  }, [token]);

  // Fetch nightly prices for the visible month
  useEffect(() => {
    api<{ prices: { date: string; direct_price: number }[] }>(
      `/api/pricing/calendar?year=${year}&month=${month + 1}`
    ).then(r => {
      const map: Record<string, number> = {};
      for (const p of r.prices) if (p.direct_price > 0) map[p.date] = p.direct_price;
      setPriceMap(map);
    }).catch(() => {});
  }, [year, month]);

  // Build day → reservations map (checkin through checkout-1)
  const dayMap: Record<string, Res[]> = {};
  for (const res of all) {
    for (const d of datesInRange(res.checkin, res.checkout)) {
      if (!dayMap[d]) dayMap[d] = [];
      dayMap[d].push(res);
    }
  }

  // Track which booking starts/ends on each date for split-cell visuals
  const checkinMap: Record<string, Res> = {};
  const checkoutMap: Record<string, Res> = {};
  for (const res of all) {
    checkinMap[res.checkin] = res;
    checkoutMap[res.checkout] = res;
  }

  const firstDow = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const cells: (number | null)[] = [
    ...Array(firstDow).fill(null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ];
  while (cells.length % 7 !== 0) cells.push(null);

  const todayStr = today.toISOString().slice(0, 10);

  // Color-code prices: green = cheap, amber = mid, coral = peak
  const allPrices = Object.values(priceMap);
  const lo = allPrices.length ? Math.min(...allPrices) : 0;
  const hi = allPrices.length ? Math.max(...allPrices) : 1;
  const priceColor = (p: number) => {
    const pct = hi > lo ? (p - lo) / (hi - lo) : 0.5;
    return pct > 0.66 ? '#c94340' : pct > 0.33 ? '#c87941' : '#17a45f';
  };

  const prev = () => month === 0 ? (setMonth(11), setYear(y => y - 1)) : setMonth(m => m - 1);
  const next = () => month === 11 ? (setMonth(0), setYear(y => y + 1)) : setMonth(m => m + 1);

  return (
    <div>
      <h1>Calendar</h1>
      <p className="sub">All blocked dates — Airbnb, VRBO, Booking.com, and direct bookings. Hover any cell for details.</p>

      {/* Legend */}
      <div style={{ display: 'flex', gap: 20, marginBottom: 20, flexWrap: 'wrap', alignItems: 'center' }}>
        {Object.entries(PLATFORM_LABEL).map(([k, label]) => (
          <div key={k} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13 }}>
            <div style={{ width: 12, height: 12, borderRadius: 3, background: PLATFORM_COLOR[k] }} />
            <span>{label}</span>
          </div>
        ))}
        <div style={{ fontSize: 13, color: '#888', marginLeft: 'auto' }}>
          {all.length} reservations · Guest names not provided by OTAs
        </div>
      </div>

      {/* Month nav */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
        <button className="btn light" style={{ padding: '6px 14px', fontSize: 16 }} onClick={prev}>‹</button>
        <h2 style={{ margin: 0, minWidth: 200, textAlign: 'center' }}>{MONTHS[month]} {year}</h2>
        <button className="btn light" style={{ padding: '6px 14px', fontSize: 16 }} onClick={next}>›</button>
        <button className="btn light" style={{ padding: '6px 12px', fontSize: 13, marginLeft: 8 }}
          onClick={() => { setMonth(today.getMonth()); setYear(today.getFullYear()); }}>
          Today
        </button>
      </div>

      {/* Calendar grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 2 }}>
        {DOWS.map(d => (
          <div key={d} style={{
            textAlign: 'center', fontSize: 12, fontWeight: 700,
            color: '#888', padding: '6px 0', letterSpacing: '0.05em',
          }}>{d}</div>
        ))}

        {cells.map((day, i) => {
          if (!day) return <div key={`empty-${i}`} style={{ minHeight: 100, background: '#f7f7f5', borderRadius: 8 }} />;

          const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
          const reses = dayMap[dateStr] || [];
          const isToday = dateStr === todayStr;
          const isPast = dateStr < todayStr;

          const checkinRes = checkinMap[dateStr];   // booking that starts today
          const checkoutRes = checkoutMap[dateStr]; // booking that ended today
          const hasBooking = reses.length > 0;      // interior day or check-in day
          const isCheckoutOnly = !hasBooking && !!checkoutRes;
          const isTurnaround = hasBooking && !!checkoutRes; // checkout + new check-in same day

          const baseAvail = isPast ? '#f5f5f3' : isToday ? '#e6f4f6' : '#fff';

          // Airbnb-style split-cell background
          let bg: string;
          if (isTurnaround) {
            // Left half = outgoing booking color, right half = incoming booking color
            const coColor = PLATFORM_COLOR[checkoutRes!.platform] || '#888';
            const ciColor = PLATFORM_COLOR[reses[0].platform] || '#888';
            bg = `linear-gradient(to right, ${coColor} 50%, ${ciColor} 50%)`;
          } else if (hasBooking && checkinRes) {
            // Check-in day: left half available, right half booking color
            const ciColor = PLATFORM_COLOR[checkinRes.platform] || '#888';
            bg = `linear-gradient(to right, ${baseAvail} 50%, ${ciColor} 50%)`;
          } else if (hasBooking) {
            // Interior day: full booking color
            bg = PLATFORM_COLOR[reses[0].platform] || '#888';
          } else if (isCheckoutOnly) {
            // Checkout day: left half booking color, right half available
            const coColor = PLATFORM_COLOR[checkoutRes!.platform] || '#888';
            bg = `linear-gradient(to right, ${coColor} 50%, ${baseAvail} 50%)`;
          } else {
            bg = baseAvail;
          }

          const price = priceMap[dateStr];
          // On fully booked interior days show nothing; on check-in/checkout/available show price
          const showPrice = price && !hasBooking && !isCheckoutOnly;

          // Tooltip: prefer the booking that starts or is active
          const tooltipText = reses[0]?.tooltip || checkoutRes?.tooltip || '';

          // Label: show on check-in day (right half) and interior days (full)
          const primaryRes = checkinRes ?? reses[0];

          return (
            <div
              key={dateStr}
              title={tooltipText}
              style={{
                minHeight: 100,
                background: bg,
                borderRadius: 8,
                border: isToday && !hasBooking && !isCheckoutOnly
                  ? '2px solid #0d5f6b' : '1px solid #e8e8e8',
                padding: '7px 7px 5px',
                position: 'relative',
                overflow: 'hidden',
                opacity: isPast && !hasBooking && !isCheckoutOnly ? 0.45 : 1,
              }}
            >
              {/* Date number — always on the left/available half */}
              <div style={{
                fontSize: 14,
                fontWeight: isToday ? 700 : 500,
                color: (hasBooking && !checkinRes) ? '#fff'       // interior: white
                     : (isCheckoutOnly && !isTurnaround) ? '#fff' // checkout half: white
                     : isToday ? '#0d5f6b'
                     : isPast ? '#bbb'
                     : '#222',
                marginBottom: 3,
                position: 'relative',
                zIndex: 1,
                // For check-in day the number sits on the left (available) half → keep dark
              }}>
                {day}
                {isToday && (
                  <span style={{
                    marginLeft: 4, fontSize: 9, fontWeight: 700,
                    background: hasBooking ? 'rgba(255,255,255,0.3)' : '#0d5f6b',
                    color: 'white', borderRadius: 4, padding: '1px 5px', verticalAlign: 'middle',
                  }}>today</span>
                )}
              </div>

              {/* Nightly price on available cells */}
              {showPrice && (
                <div style={{ fontSize: 11, fontWeight: 700, color: priceColor(price!), position: 'relative', zIndex: 1 }}>
                  ${Math.round(price!)}
                </div>
              )}

              {/* Booking label — anchored to the right (booking) half for check-in days, full cell for interior */}
              {primaryRes && (hasBooking || isCheckoutOnly) && (
                <div style={{
                  position: 'absolute',
                  // Check-in day: label sits in right half; interior/checkout: left edge
                  left: (hasBooking && checkinRes && !isTurnaround) ? '52%' : 7,
                  right: 7,
                  bottom: 6,
                  zIndex: 1,
                  overflow: 'hidden',
                }}>
                  {primaryRes.resUrl ? (
                    <a
                      href={primaryRes.resUrl}
                      target="_blank"
                      rel="noreferrer"
                      title={primaryRes.tooltip}
                      onClick={e => e.stopPropagation()}
                      style={{
                        display: 'block',
                        color: 'rgba(255,255,255,0.9)',
                        fontSize: 9,
                        fontWeight: 700,
                        textDecoration: 'none',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                        lineHeight: 1.4,
                      }}
                    >
                      {primaryRes.label}
                    </a>
                  ) : (
                    <div style={{
                      color: 'rgba(255,255,255,0.9)',
                      fontSize: 9,
                      fontWeight: 700,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      lineHeight: 1.4,
                    }}>
                      {primaryRes.label}
                    </div>
                  )}
                </div>
              )}

              {/* Multiple bookings on same day (rare but possible) */}
              {reses.length > 1 && (
                <div style={{
                  position: 'absolute', bottom: 6, right: 6, zIndex: 1,
                  fontSize: 8, color: 'rgba(255,255,255,0.7)', fontWeight: 700,
                }}>+{reses.length - 1}</div>
              )}
            </div>
          );
        })}
      </div>

      <div style={{ marginTop: 20, padding: '12px 16px', background: '#f5f5f3', borderRadius: 8, fontSize: 12, color: '#666' }}>
        <strong>Note:</strong> Airbnb and VRBO iCal feeds don't include guest names — this is an OTA privacy policy.
        Airbnb pills show the last 4 digits of the guest's phone and link directly to the reservation in your Airbnb host portal.
        For full guest details, check your Airbnb/VRBO host apps.
      </div>
    </div>
  );
}
