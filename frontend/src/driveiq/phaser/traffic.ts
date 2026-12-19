import { gradient, shop, svg, tree } from "./street";

const paint = gradient("leaf", "#acd766", "#569858", "#246c59")
  + gradient("glass", "#314258", "#7aabad")
  + gradient("road", "#505568", "#767784");
const cafe = shop(0, 65, "Cafe", "#ffc186", "#af4835", ["#ffd593","#ef8359","#ffedc9"]);
const market = shop(0, 85, "Market", "#ffe3a4", "#23746a", ["#e85633","#9bb644","#ffc04f"]);
const lamp = `<path d="M0 340V118q0-29 30-29h39" stroke="#42515b" stroke-width="9" fill="none"/>
  <path d="M48 93q8-23 65-10l7 10z" fill="#294358"/><path d="M58 95h51" stroke="#fff5ba" stroke-width="6"/>`;

export const junction = svg(1280, 720, `${paint}
  <path d="M0 263l1280-110v567H0" fill="#f1c59b"/>
  <path d="M744 145h99l304 575H570z" fill="url(#road)"/>
  <path d="M795 150l8 125m27 226 26 240" stroke="#ffce72" stroke-width="6"/>
  <path d="M715 243l169-14M682 529l344-38" stroke="#fff6dc" stroke-width="8"/>
  <g transform="translate(0 15) skewY(-8)">
    <g transform="translate(46 0)">${market}</g>
    <g transform="translate(353 0)">${cafe}</g>
    ${tree(27,.86)}${tree(286,.67)}
    <g transform="translate(118 0)">${lamp}</g>
  </g>
  <g transform="translate(939 -30) scale(.86 .76)">${market}${tree(335,.93)}</g>
  <path d="M0 390L694 293M925 260l355-50M0 665l585-82m480-67 215-30" stroke="#fbedd0" stroke-width="22"/>
  <path d="M0 390L694 293M925 260l355-50M0 665l585-82m480-67 215-30" stroke="#493f49" stroke-width="21" stroke-dasharray="32 34"/>
  <g transform="skewY(-8)">
    <path d="M0 400h1280v254H0z" fill="url(#road)"/>
    <path d="M0 414h660m307 0h313M0 641h583m489 0h208" stroke="#ffcd77" stroke-width="5"/>
    <path d="M0 524h666m340 0h275" stroke="#fff4d7" stroke-width="6" stroke-dasharray="58 38"/>
    <path d="M682 405l-23 111m393 18 57 111" stroke="#fff9df" stroke-width="13"/>
    <path d="M478 463h90m-27-18 27 18-27 18" stroke="#fff9df" stroke-width="10" fill="none"/>
  </g>
  <path d="M0 703l557-78m561-65 162-23" stroke="#d39872" stroke-width="4"/>`);

export const boulevard = svg(1280, 720, `${paint}
  <path d="M0 190h1280v530H0" fill="#f6c28b"/>
  <g transform="translate(0 5) scale(1 .74)">
    <g transform="translate(50 0)">${cafe}</g>
    <g transform="translate(618 0)">${market}</g>
    <g transform="translate(925 0)">${cafe}</g>
    ${tree(114,.79)}${tree(475,.98)}${tree(1140,.78)}
    <g transform="translate(575 0)">${lamp}</g>
  </g>
  <path d="M0 279h1280v441H0z" fill="url(#road)"/>
  <path d="M0 274h1280M0 514h1280" stroke="#f9e7c4" stroke-width="14"/>
  <path d="M0 274h1280M0 514h1280" stroke="#343a48" stroke-dasharray="40 40" stroke-width="14"/>
  <path d="M0 391h1280M0 622h1280" stroke="#fff8de" stroke-width="6" stroke-dasharray="76 52"/>
  <path d="M0 293h1280M0 493h1280M0 535h1280" stroke="#f8c86d" stroke-width="4"/>`);

export const signal = svg(84, 264, `
  <rect x="36" y="159" width="12" height="103" rx="5" fill="#334353"/>
  <rect x="18" y="251" width="48" height="13" rx="6" fill="#283844"/>
  <rect x="4" y="2" width="76" height="183" rx="20" fill="#1e2d3d" stroke="#ffca56" stroke-width="5"/>
  ${[39,93,147].map(y=>`<circle cx="42" cy="${y}" r="22" fill="#40505b" stroke="#111f2d" stroke-width="5"/>`).join("")}`);

export function front(color: string, emergency = false) {
  return svg(160, 140, `${gradient("body", "#fffde8", color, color)}${gradient("glass", "#2e4761", "#74a3b5")}
    <ellipse cx="80" cy="129" rx="78" ry="10" fill="#252132" opacity=".36"/>
    <path d="M26 103v23m108-23v23" stroke="#202433" stroke-width="19"/>
    <path d="M9 110V76l12-45q3-14 19-14h80q16 0 19 14l12 45v34q0 12-12 12H21Q9 122 9 110" fill="url(#body)" stroke="#3b4959" stroke-width="2"/>
    <path d="M24 64l8-30q2-7 10-7h76q9 0 11 8l7 29z" fill="url(#glass)"/>
    <path d="M34 60l27-30h19L53 60" fill="white" opacity=".3"/>
    <path d="M7 59h9m128 0h9M53 100h54" stroke="#2c3849" stroke-width="12"/>
    <path d="M21 90l16 3m86 0 16-3" stroke="#fffbcd" stroke-width="10"/>
    <rect x="61" y="109" width="38" height="9" rx="3" fill="#ffcf53"/>
    ${emergency ? `<path d="M45 14h33" stroke="#ed3747" stroke-width="13"/><path d="M82 14h33" stroke="#2c6ffa" stroke-width="13"/>
      <path d="M12 76h136" stroke="#e33539" stroke-width="7"/>` : ""}
  `);
}
