import { gradient, svg } from "./street";

const ink = "#202b37";
const red = "#d83229";
const icons: Record<number, string> = {
  11: '<path d="M-41-54h45l42 54-42 54h-45L2 0z"/>',
  12: '<path d="M-53 45L-21-22l12 67z"/><path d="M-8-24l10-4 7 15-9 4zm20 25 13 6-6 13-14-5zm-13 30 14-6 4 17H0zm27 9 4-11 12 9v5z"/>',
  13: `<circle cx="-15" cy="-21" r="9"/><circle cx="23" cy="-8" r="7"/>
    <path d="M-17-6l-5 25-15 22m16-22 18 19m-17-39-15 15m17-15L9 13l13-9 4 20 11 15m-11-15L13 41" stroke="${ink}" stroke-width="10" fill="none"/>
    <path d="M-23-11h14l6 36h-29zM16 3h11l7 24H14z"/>`,
  15: `<path d="M-32 44l14-21V-8l-7-11M32 44L18 23V-8l7-11" fill="none" stroke="${ink}" stroke-width="10"/>`,
  16: `<path d="M-25 8v-12l8-20h33l8 20V8zM-15-6H15l-5-11h-20z" fill-rule="evenodd"/>
    <path d="M-16 10q-22 10 0 18t-12 16M16 10Q-6 20 16 28t-2 17" fill="none" stroke="${ink}" stroke-width="6"/>`,
  17: '<rect x="-55" y="-13" width="110" height="26" rx="4" fill="white"/>',
  18: '<text y="30" font-size="86">50</text>',
  19: [-1,1].map(s=>`<g transform="translate(${31*s} 0)" fill="${s===1?ink:red}">
    <path d="M-25 19v-24l9-25h32l9 25v24h-6v8H9v-8H-9v8h-10v-8z"/>
    <path d="M-17-5l6-18h22l6 18" fill="white"/>
    <circle cx="-16" cy="6" r="4" fill="white"/><circle cx="16" cy="6" r="4" fill="white"/>
  </g>`).join(""),
  22: `<path d="M-45-11h27l40-25v72l-40-25h-27z"/>
    <path d="M34-20q14 20 0 40m11-51q22 31 0 62" fill="none" stroke="${ink}" stroke-width="6"/>`,
  24: '<path d="M-9 55v-77a9 9 0 0 1 18 0v77zM-57 33L-37 54-17 33h-13V-46h-14v79zm75-59 20-23 20 23H45v77H31v-77z" fill="white"/>',
  26: '<path d="M-61-14h62v-25L62 0 1 39V14h-62z" fill="white"/>',
  27: `<rect x="-40" y="-51" width="80" height="96" rx="13" fill="white"/>
    <rect x="-32" y="-31" width="64" height="42" rx="5" fill="#16518c"/>
    <path d="M-26 44v8m52-8v8" stroke="white" stroke-width="12"/>
    <circle cx="-24" cy="27" r="7" fill="#16518c"/><circle cx="24" cy="27" r="7" fill="#16518c"/>`,
  42: '<text y="30" font-size="86">25</text>',
};

export function roadSign(id: number) {
  const label = ({ 24: "Divided highway begins", 25: "Toll Gate", 26: "One Way", 27: "Bus Stop", 42: "School zone" } as Record<number,string>)[id];
  const cross = id === 14 || id === 44;
  let face = `<circle r="82" fill="${id===17 ? red : id===20 ? "#175697" : "#fffefa"}" stroke="${red}" stroke-width="13"/>
    ${icons[id] ?? ""}${id===20 || id===22 ? `<path d="M-56-56L56 56" stroke="${red}" stroke-width="13"/>` : ""}`;
  if (id === 11) face = `<rect x="-80" y="-78" width="160" height="156" rx="9" fill="#ffce36" stroke="${ink}" stroke-width="6"/>${icons[id]}`;
  else if (cross) face = [-39,39].map(angle=>`<g transform="rotate(${angle})">
    <rect x="-107" y="-16" width="214" height="32" rx="3" fill="white" stroke="${red}" stroke-width="6"/>
    <path d="M-99 0h30M69 0h30" stroke="${red}" stroke-width="22"/></g>`).join("");
  else if (id < 17) face = `<path d="M0-91L96 72H-96z" fill="#fffdf1" stroke="${red}" stroke-width="13"/>${icons[id]}`;
  else if (id === 21) face = `<path d="M-35-84h70l49 49v70L35 84h-70l-49-49v-70z" fill="${red}" stroke="white" stroke-width="7"/>
    <text y="17" fill="white" font-size="48">STOP</text>`;
  else if (id === 23) face = `<rect x="-202" y="-75" width="404" height="150" rx="14" stroke="white" stroke-width="7" fill="#126452"/>
    <path d="M0-69V69" stroke="white" stroke-width="3"/>
    <g fill="white" font-size="29"><text x="-99" y="-32">Mumbai</text><text x="-99" y="4">120 km</text>
    <text x="99" y="-32">Pune</text><text x="99" y="4">80 km</text></g>
    <path d="M-99 57V24m-15 15 15-15 15 15m165 17 34-32m-27 0h27v26" stroke="white" stroke-width="7" fill="none"/>`;
  else if (id >= 24 && id <= 27) face = `<rect x="-111" y="-72" width="222" height="144" rx="10" stroke="white" stroke-width="6" fill="#16518c"/>
    ${id===25 ? '<g fill="white" font-size="36"><text y="-9">Toll Gate</text><text y="40">500 m</text></g>' : icons[id]}`;
  return svg(428,325,`${gradient("post","#778593","#37434d")}
    <g transform="translate(214 105)" font-weight="bold" font-family="Arial" text-anchor="middle" fill="${ink}">
      <ellipse cy="208" rx="53" ry="9" opacity=".2"/>
      <path d="M0 22v182" stroke="url(#post)" stroke-width="14"/>
      <path d="M0 27v180" stroke="#465669" stroke-width="12"/>
      ${face}
      ${label && id !== 25 ? `<rect x="-139" y="97" width="278" height="44" rx="7" fill="white"/>
      <text y="128" font-size="23">${label}</text>` : ""}
    </g>`);
}
