import React from 'react';
import clsx from 'clsx';
import {STATUSES, TIERS, formatMinutes} from '@site/src/lib/catalog';

const tierLabel = Object.fromEntries(TIERS.map((t) => [t.id, t]));
const statusLabel = Object.fromEntries(STATUSES.map((s) => [s.id, s]));

export function Badge({kind, children, title}) {
  return (
    <span className={clsx('aai-badge', `aai-badge--${kind}`)} title={title}>
      {children}
    </span>
  );
}

export function TierBadge({tier}) {
  const t = tierLabel[tier];
  return <Badge kind={`tier-${tier}`} title={t?.help}>{t?.label || tier}</Badge>;
}

export function StatusBadge({status}) {
  const s = statusLabel[status];
  return <Badge kind={`status-${status}`} title={s?.help}>{s?.label || status}</Badge>;
}

export function LevelBadge({level}) {
  return <Badge kind="level" title={`Level ${level}`}>L{level}</Badge>;
}

export function TimeBadge({minutes}) {
  return <Badge kind="time" title="Estimated time">{formatMinutes(minutes)}</Badge>;
}

export function AvailabilityBadge({availability}) {
  if (availability === 'available') return null;
  return <Badge kind="planned" title="Planned for the Ignite 2026 upgrade; content not yet published">Planned</Badge>;
}

export function ModuleBadges({m}) {
  return (
    <span className="aai-badges">
      <TierBadge tier={m.tier} />
      <StatusBadge status={m.status} />
      <LevelBadge level={m.level} />
      <TimeBadge minutes={m.timeMinutes} />
      <AvailabilityBadge availability={m.availability} />
    </span>
  );
}
