import { useEffect, useState } from 'react';

import { CountdownBanner } from '../../shared/ui';

const dayMs = 86_400_000;

function daysUntilNewYear() {
  const now = new Date();
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  const newYear = Date.UTC(now.getFullYear() + 1, 0, 1);
  return (newYear - today) / dayMs;
}

export function NewYearCountdown() {
  const [days, setDays] = useState(daysUntilNewYear);

  useEffect(() => {
    const refresh = () => setDays(daysUntilNewYear());
    const timer = window.setInterval(refresh, 60_000);
    document.addEventListener('visibilitychange', refresh);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, []);

  return <CountdownBanner days={days} animate />;
}
