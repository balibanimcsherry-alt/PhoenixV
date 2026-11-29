import { Waves, BedDouble, Bath, Users, MapPin, Heart, ShieldCheck, Star, Baby, Dumbbell, Flame } from 'lucide-react';
import { useState, useEffect } from 'react';
import Header from './Header';
import Footer from './Footer';
import BookingBar from './BookingBar';
import WeatherWidget from './WeatherWidget';
import PhotoGallery from './PhotoGallery';
import SEOMeta from './SEOMeta';
import LocalGuide from './LocalGuide';
import { amenities, reviews } from './content';
import { api } from './api';

type MarketingSpot = { id: number; title: string; body: string; cta_text: string; cta_url: string; bg_color: string; location: string; };

function HomeSpots() {
  const [spots, setSpots] = useState<MarketingSpot[]>([]);
  useEffect(() => {
    api<MarketingSpot[]>('/api/marketing/spots?location=home_banner').then(setSpots).catch(() => {});
  }, []);
  if (!spots.length) return null;
  return (
    <section style={{ padding: '0 24px 8px' }}>
      <div style={{ maxWidth: 1200, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 10 }}>
        {spots.map(s => (
          <div key={s.id} style={{ background: s.bg_color, borderRadius: 14, padding: '16px 22px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap' }}>
            <div>
              <strong style={{ color: '#0a4f5e', fontSize: 16 }}>{s.title}</strong>
              {s.body && <p style={{ margin: '4px 0 0', color: '#334', fontSize: 14 }}>{s.body}</p>}
            </div>
            {s.cta_text && s.cta_url && (
              <a href={s.cta_url} style={{ display: 'inline-block', padding: '9px 22px', background: '#0a4f5e', color: '#fff', borderRadius: 9, fontSize: 14, fontWeight: 700, textDecoration: 'none', whiteSpace: 'nowrap' }}>
                {s.cta_text}
              </a>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}

export default function Home(){
  return <div>
    <SEOMeta
      title="Orange Beach Vacation Rental | 3BR Beachfront Condo | Coastal Haven at Phoenix V"
      description="Book direct and save. Coastal Haven is a 3-bedroom Gulf-front condo at Phoenix V — 14th floor, Orange Beach, Alabama. Sleeps 10, indoor pool, direct beach access. No OTA fees."
      canonical="/"
    />
    <Header/>
    <main>
      <section className="hero">
        <img src="/images/balcony.jpg" alt="Gulf-front balcony at Coastal Haven" className="hero-img-base"/>
        <div className="hero-shade"/>
        <div className="hero-copy"><div className="eyebrow">PHOENIX V • ORANGE BEACH, ALABAMA</div><h1>Orange Beach Beachfront Vacation Rental for Families</h1><p>Wake up above the sugar-white sand in a relaxed 14th-floor Gulf-front condo made for reconnecting, unwinding and making beach memories.</p><div className="hero-pills"><span><BedDouble/>3 bedrooms</span><span><Bath/>2 baths</span><span><Users/>Up to 10 guests</span><span><Waves/>Oceanfront</span></div></div>
<BookingBar/>
      </section>

      <WeatherWidget/>
      <HomeSpots/>

      <section className="trust-strip"><div><Star/>Guest favorite</div><div><ShieldCheck/>Professionally cleaned</div><div><Heart/>Family focused</div><div><MapPin/>Direct beach access</div></section>

      <section id="stay" className="split-section"><div className="split-copy"><div className="eyebrow dark">COASTAL HAVEN</div><h2>3-Bedroom Beachfront Condo on the Alabama Gulf Coast</h2><p>Coastal Haven is a spacious 3-bedroom, 2-bath oceanfront condo at Phoenix V. The primary suite opens to the balcony, the kitchen is ready for family meals, and the open living room keeps everyone together without feeling crowded.</p><div className="stat-grid"><div><strong>14th</strong><span>floor</span></div><div><strong>3</strong><span>bedrooms</span></div><div><strong>4</strong><span>beds</span></div><div><strong>10</strong><span>max guests</span></div></div></div><img src="/images/living-ocean.jpg" alt="Living room with Gulf view"/></section>

      <section id="amenities" className="section sand"><div className="section-head"><div><div className="eyebrow dark">RESORT DAYS, EASY NIGHTS</div><h2>Everything families want in one place.</h2></div><p>Beach time, pool time, quiet mornings and easy dinners — without getting back in the car.</p></div>
        <div className="amenity-feature-grid"><article><Baby/><h3>Made for families</h3><p>Splash pad, shallow play areas and roomy living spaces.</p></article><article><Waves/><h3>Steps from the sand</h3><p>Direct beachfront access and outdoor showers.</p></article><article><Dumbbell/><h3>Stay active</h3><p>Fitness center, tennis, racquetball and sauna.</p></article><article><Flame/><h3>Slow evenings</h3><p>Hot tubs, grills and a private balcony above the Gulf.</p></article></div>
        <div className="amenities-list">{amenities.map(x=><span key={x}>✓ {x}</span>)}</div>
      </section>

      <section id="gallery" className="section gallery-section">
        <div className="section-head"><div><div className="eyebrow dark">TAKE A LOOK AROUND</div><h2>55 photos. Every room, every view.</h2></div><p>Tap any photo to open full screen. Click again to zoom.</p></div>
        <PhotoGallery/>
      </section>

      <section className="section book-direct"><div><div className="eyebrow">BOOK DIRECT</div><h2>Book Direct and Save — No Airbnb or VRBO Fees</h2><p>Direct website rates are designed to be about 10% below comparable Airbnb pricing when enabled by the owner. Exact totals, taxes and fees are shown before checkout.</p></div><a className="btn light" href="/book">See your dates</a></section>

      <section id="reviews" className="section"><div className="section-head"><div><div className="eyebrow dark">GUEST LOVE</div><h2>What Our Guests Say About Coastal Haven</h2></div></div><div className="review-grid">{reviews.map(r=><article key={r.source}><div className="stars">★★★★★</div><blockquote>{r.text}</blockquote><div><strong>{r.source}</strong><span>{r.rating}</span></div></article>)}</div></section>

      <LocalGuide />

      <section className="section webcam-section">
        <div className="section-head"><div><div className="eyebrow dark">LIVE FROM THE BEACH</div><h2>See the Gulf right now.</h2></div><p>Watch the waves live from Perdido Beach Blvd in Orange Beach — just minutes from Coastal Haven.</p></div>
        <div className="webcam-wrap">
          <iframe
            src="https://www.youtube.com/embed/5Ijk8QsR-nw?autoplay=1&mute=1&loop=1&playlist=5Ijk8QsR-nw"
            title="Live Orange Beach Webcam"
            className="webcam-iframe"
            allow="autoplay; fullscreen"
            allowFullScreen
          />
        </div>
      </section>

      <section className="section faq"><div className="section-head"><div><div className="eyebrow dark">GOOD TO KNOW</div><h2>Simple answers before you book.</h2></div></div>{[
        ['What time is check-in and checkout?','Check-in begins at 4:00 PM. Checkout is by 10:00 AM.'],
        ['Is parking included?','Phoenix V requires a paid parking pass. Current listing guidance is $55 per vehicle, typically limited to two vehicles per reservation.'],
        ['Can we bring pets?','No. Phoenix V HOA rules do not allow pets for this rental.'],
        ['Are parties or smoking allowed?','No parties and no smoking. Quiet hours are 10 PM–8 AM.'],
        ['How old do I need to be to book?','The primary renter must be at least 25.'],
        ['Is the condo directly on the beach?','Yes. Phoenix V has direct beach access, and Coastal Haven has an unobstructed Gulf-facing balcony.']
      ].map(([q,a])=><details key={q}><summary>{q}</summary><p>{a}</p></details>)}</section>
      <section className="section map-section">
        <div className="section-head"><div><div className="eyebrow dark">FIND US</div><h2>Phoenix V, Orange Beach.</h2></div><p>24400 Perdido Beach Blvd · Orange Beach, AL 36561. Right on the Gulf with direct beach access.</p></div>
        <div className="map-wrap">
          <iframe
            title="Phoenix V location"
            src="https://maps.google.com/maps?q=24400+Perdido+Beach+Blvd+Orange+Beach+AL+36561&t=k&z=15&output=embed"
            className="map-iframe"
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
          />
        </div>
      </section>
    </main>
    <Footer />
    <BookingBar floating/>
  </div>
}
