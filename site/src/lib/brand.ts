// Theme colours as plain values (for generated images; CSS has the same in global.css).
import { client as c } from './client';
const themes = {
  navy: ['#1d3557', '#e76f51'], forest: ['#1f4d3a', '#e9a03b'], slate: ['#2f3e46', '#2a9d8f'],
  terracotta: ['#7a3e2b', '#e9b949'], charcoal: ['#222222', '#f4b400'],
} as const;
export const [brandColor, accentColor] = themes[c.theme] ?? themes.navy;
export const initials = c.name.split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();
export const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
