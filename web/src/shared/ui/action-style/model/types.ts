export type ActionVariant =
  | 'homePrimary'
  | 'homeSecondary'
  | 'primary'
  | 'share'
  | 'shareCompact'
  | 'copy'
  | 'text'
  | 'addGift'
  | 'dangerOutline';

export type Appearance = { variant?: ActionVariant };
