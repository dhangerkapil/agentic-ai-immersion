// Register workshop components globally so module and track pages can use them without imports.
import MDXComponents from '@theme-original/MDXComponents';
import ModuleHeader from '@site/src/components/ModuleHeader';
import TrackModules, {TrackSummary} from '@site/src/components/TrackModules';
import {ModuleBadges, StatusBadge, TierBadge} from '@site/src/components/Badges';

export default {
  ...MDXComponents,
  ModuleHeader,
  TrackModules,
  TrackSummary,
  ModuleBadges,
  StatusBadge,
  TierBadge,
};
