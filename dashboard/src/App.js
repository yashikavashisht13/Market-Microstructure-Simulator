import React, { useState, useEffect, useRef } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { TrendingUp, Activity, BarChart2, Radio, Layers, Cpu } from 'lucide-react';

export default function App() {
  const [connected, setConnected] = useState(false);
  const [marketData, setMarketData] = useState({ best_bid: null, best_ask: null, spread: null, avg_latency: 0.0 });
  const [bidsDepth, setBidsDepth] = useState([]);
  const [asksDepth, setAsksDepth] = useState([]);
  const [trades, setTrades] = useState([]);
  const [priceHistory, setPriceHistory] = useState([]);
  const ws = useRef(null);

  useEffect(() => {
    ws.current = new WebSocket('ws://localhost:8000/ws');

    ws.current.onopen = () => setConnected(true);
    ws.current.onclose = () => setConnected(false);
    
    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'BOOK_UPDATE') {
        setMarketData({
          best_bid: data.best_bid,
          best_ask: data.best_ask,
          spread: data.spread,
          avg_latency: data.avg_latency || 0.0
        });
        setBidsDepth(data.bids_depth || []);
        setAsksDepth(data.asks_depth || []);
      } else if (data.type === 'TRADE') {
        const newTrade = {
          price: data.price,
          quantity: data.quantity,
          timestamp: new Date(data.timestamp * 1000).toLocaleTimeString()
        };
        
        setTrades(prev => [newTrade, ...prev].slice(0, 10));
        setPriceHistory(prev => [...prev, { time: newTrade.timestamp, price: newTrade.price }].slice(-20));
      }
    };

    return () => ws.current.close();
  }, []);

  return (
    <div style={{ backgroundColor: '#0f172a', color: '#f8fafc', minHeight: '100vh', padding: '24px', fontFamily: 'sans-serif' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #334155', paddingBottom: '16px', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0 }}>Market Microstructure Simulator</h1>
          <p style={{ color: '#94a3b8', margin: '4px 0 0 0' }}>Real-time LOB Matcher & Level 2 Data Engine</p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', backgroundColor: connected ? '#064e3b' : '#7f1d1d', padding: '8px 16px', borderRadius: '20px' }}>
          <Radio size={16} color={connected ? '#4ade80' : '#f87171'} />
          <span style={{ fontSize: '14px', fontWeight: '500', color: connected ? '#4ade80' : '#f87171' }}>
            {connected ? 'LIVE FEED ACTIVE' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      {/* Metric Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', color: '#4ade80', marginBottom: '8px' }}><TrendingUp size={20} /> <span style={{ marginLeft: '8px', color: '#94a3b8' }}>Best Bid</span></div>
          <div style={{ fontSize: '28px', fontWeight: 'bold' }}>{marketData.best_bid ? `₹${Number(marketData.best_bid).toFixed(2)}` : '—'}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', color: '#f87171', marginBottom: '8px' }}><TrendingUp size={20} style={{ transform: 'rotate(180deg)' }} /> <span style={{ marginLeft: '8px', color: '#94a3b8' }}>Best Ask</span></div>
          <div style={{ fontSize: '28px', fontWeight: 'bold' }}>{marketData.best_ask ? `₹${Number(marketData.best_ask).toFixed(2)}` : '—'}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', color: '#38bdf8', marginBottom: '8px' }}><Activity size={20} /> <span style={{ marginLeft: '8px', color: '#94a3b8' }}>Bid-Ask Spread</span></div>
          <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#38bdf8' }}>{marketData.spread ? `₹${Number(marketData.spread).toFixed(2)}` : '—'}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #eab308' }}>
          <div style={{ display: 'flex', alignItems: 'center', color: '#eab308', marginBottom: '8px' }}><Cpu size={20} /> <span style={{ marginLeft: '8px', color: '#94a3b8' }}>Engine Latency</span></div>
          <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#eab308' }}>{marketData.avg_latency ? `${marketData.avg_latency} μs` : '0.00 μs'}</div>
        </div>
      </div>

      {/* Level 2 Market Depth Component Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 16px 0', color: '#4ade80', fontSize: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}><Layers size={16} /> Resting Bids (Buy Depth)</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {bidsDepth.length === 0 ? (
              <div style={{ color: '#64748b', fontSize: '14px', padding: '8px' }}>Empty Book Tier</div>
            ) : (
              bidsDepth.map((b, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 12px', backgroundColor: '#0f172a', borderRadius: '6px', borderLeft: '4px solid #4ade80' }}>
                  <span style={{ fontWeight: 'bold', color: '#4ade80' }}>₹{b.price ? Number(b.price).toFixed(2) : '0.00'}</span>
                  <span style={{ color: '#94a3b8', fontSize: '14px' }}>{b.quantity} units</span>
                </div>
              ))
            )}
          </div>
        </div>

        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 16px 0', color: '#f87171', fontSize: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}><Layers size={16} /> Resting Asks (Sell Depth)</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {asksDepth.length === 0 ? (
              <div style={{ color: '#64748b', fontSize: '14px', padding: '8px' }}>Empty Book Tier</div>
            ) : (
              asksDepth.map((a, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 12px', backgroundColor: '#0f172a', borderRadius: '6px', borderLeft: '4px solid #f87171' }}>
                  <span style={{ fontWeight: 'bold', color: '#f87171' }}>₹{a.price ? Number(a.price).toFixed(2) : '0.00'}</span>
                  <span style={{ color: '#94a3b8', fontSize: '14px' }}>{a.quantity} units</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Chart and History Section */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', padding: '24px', borderRadius: '12px', border: '1px solid #334155', minHeight: '350px' }}>
          <h3 style={{ margin: '0 0 20px 0', display: 'flex', alignItems: 'center', gap: '8px' }}><BarChart2 size={18} /> Transaction Price Feed (Last 20 Trades)</h3>
          <div style={{ width: '100%', height: '300px' }}>
            <ResponsiveContainer>
              <LineChart data={priceHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="time" stroke="#94a3b8" />
                <YAxis domain={['auto', 'auto']} stroke="#94a3b8" />
                <Tooltip contentStyle={{ backgroundColor: '#1e293b', borderColor: '#334155', color: '#fff' }} />
                <Line type="monotone" dataKey="price" stroke="#38bdf8" strokeWidth={3} dot={{ fill: '#38bdf8', r: 5 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div style={{ backgroundColor: '#1e293b', padding: '24px', borderRadius: '12px', border: '1px solid #334155', display: 'flex', flexDirection: 'column' }}>
          <h3 style={{ margin: '0 0 16px 0' }}>Live Trade History</h3>
          <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {trades.length === 0 ? (
              <div style={{ color: '#64748b', textAlign: 'center', marginTop: '40px' }}>Awaiting market executions...</div>
            ) : (
              trades.map((t, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', padding: '10px', backgroundColor: '#0f172a', borderRadius: '6px', borderLeft: '4px solid #38bdf8' }}>
                  <div>
                    <span style={{ fontWeight: 'bold', color: '#f8fafc' }}>{t.quantity} shares</span>
                    <span style={{ color: '#94a3b8', fontSize: '12px', marginLeft: '8px' }}>@ ₹{t.price}</span>
                  </div>
                  <span style={{ color: '#64748b', fontSize: '12px' }}>{t.time}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}