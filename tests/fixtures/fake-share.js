// a phone's share sheet in the test browser (task 0062): navigator.share takes files and remembers them
Object.defineProperty(navigator, 'canShare', { configurable: true, value: o => !!(o && o.files && o.files.length) });
Object.defineProperty(navigator, 'share', { configurable: true, value: async o => { window.__shared = (o.files || []).map(f => [f.name, f.type, f.size]); } });
