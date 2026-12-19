import { gradient, svg, tree } from "./street";
import { bend, restrictionEnd } from "./passing";

const colors = gradient("leaf", "#bdd961", "#639d49", "#246347")
  + gradient("grass", "#c4cf69", "#87ad58", "#4d874d")
  + gradient("road", "#555765", "#797780");

const shrine = `<g transform="translate(1480 103)">
  <path d="M80 38V-51" stroke="#7b4232" stroke-width="4"/>
  <path d="M81-49q36-7 62 8l-29 4 29 14q-27-10-62-3" fill="#fa6a24"/>
  <path d="M24 122Q49 91 58 51L80 9l22 42q9 40 34 71" fill="#fff0c3" stroke="#eb9d50" stroke-width="5"/>
  <path d="M55 52h50M45 76h70M32 101h96" stroke="#ec8346" stroke-width="9"/>
  <circle cx="80" cy="7" r="10" fill="#efac31"/>
  <rect x="9" y="121" width="142" height="99" rx="5" fill="#ffc882"/>
  <path d="M0 119h160M3 211h154" stroke="#b64f32" stroke-width="13"/>
  <path d="M54 204v-45q26-47 52 0v45" fill="#643845"/>
  <path d="M25 131v72m110-72v72" stroke="#fff1c5" stroke-width="13"/>
  <path d="M48 214h64m-76 12h88" stroke="#ffe3aa" stroke-width="12"/>
</g>`;

function sign(x: number, end: boolean) {
  return `<g transform="translate(${x} ${211 + bend(x)})">
    <path d="M0 32v102" stroke="#565459" stroke-width="10"/>
    <path d="M0 32v102" stroke="#f9e6ca" stroke-width="9" stroke-dasharray="16 18"/>
    <circle r="47" fill="#fffcec" stroke="${end ? "#595866" : "#d83e32"}" stroke-width="9"/>
    ${[-1,1].map((s,i)=>`<g transform="translate(${s*18} 0)" fill="${i || end ? "#30313d" : "#de4231"}">
      <path d="M-15 13V0l5-13h20l5 13v13zM-13 11h7v6h-7zm19 0h7v6H6z"/>
      <path d="M-10 0l3-9H7l3 9" fill="#fcf4e6"/>
      <circle cx="-9" cy="6" r="2.5" fill="white"/><circle cx="9" cy="6" r="2.5" fill="white"/>
    </g>`).join("")}
    ${end ? '<path d="M-30 30l60-60" stroke="#40414b" stroke-width="8"/>' : ""}
    <rect x="-96" y="56" width="192" height="35" rx="6" fill="#fffcec" stroke="#454650" stroke-width="3"/>
    <text y="80" text-anchor="middle" font-family="Arial" font-size="18" font-weight="bold" fill="#343347">${end ? "RESTRICTION ENDS" : "NO OVERTAKING"}</text>
  </g>`;
}

function bushes(x: number, y: number, size: number) {
  return `<g transform="translate(${x} ${y}) scale(${size})">
    <ellipse rx="123" ry="19" fill="#385e37" opacity=".42"/>
    <path d="M-113 0q-38-72 30-87 8-81 84-65 42-24 73 45 68 5 42 107z" fill="url(#leaf)"/>
    <circle cx="-54" cy="-48" r="62" fill="url(#leaf)"/>
    <circle cx="61" cy="-54" r="57" fill="url(#leaf)"/>
    <path d="M-42-70l-15-20m16 22 8-25m104 49 16-20" stroke="#bfda72" stroke-width="7"/>
  </g>`;
}

// Two adjoining sections keep individual textures below 4096 pixels wide.
export function country(section: number) {
  const road = "M0 463H2010C2150 463 2290 559 2430 559H5500";
  const scenery = `${colors}
    <path fill="url(#grass)" d="M0 186Q450 104 850 203T1650 189T2450 197T3250 220T4050 170T5500 141V720H0z"/>
    ${Array.from({ length: 34 }, (_,i) => {
      const x = i * 166;
      if (Math.abs(x - 1560) < 137 || Math.abs(x - 1760) < 70) return "";
      return `<g transform="translate(0 ${bend(x)})">${tree(x, .71 + .29 * Math.cos(i*3))}
        ${bushes(x + 55, 341, .46 + (i%3)*.13)}</g>`;
    }).join("")}
    ${shrine}
    <g fill="none">
      <path d="${road}" stroke="#d49761" stroke-width="249"/>
      <path d="${road}" stroke="url(#road)" stroke-width="222"/>
      <path d="${road}" stroke="#fff4d9" stroke-dasharray="65 51" stroke-width="6"/>
      <path d="${road}" transform="translate(0 -98)" stroke="#fff0bb" stroke-width="5"/>
      <path d="${road}" transform="translate(0 98)" stroke="#fff0bb" stroke-width="5"/>
    </g>
    ${sign(1760, false)}${sign(restrictionEnd, true)}
    ${Array.from({length: 38}, (_,i)=>bushes(i*147, 755, .56 + .3 * Math.sin(i*6.8))).join("")}
  `;
  return svg(2750, 720, `<g transform="translate(${-2750 * section} 0)">${scenery}</g>`);
}

export const hillside = svg(530, 720, `${colors}
  <path d="M0 720Q40 489 273 357L530 720" fill="#709644"/>
  ${bushes(146,702,1.15)}${bushes(299,671,1.41)}
  <g transform="translate(0 301)">${tree(221,1.21)}${tree(382,1.05)}</g>
  ${bushes(341,755,1.4)}${bushes(113,752,.85)}`);

export const lorry = svg(450, 232, `
  ${gradient("cab","#ffda76","#fba337","#bc5825")}
  ${gradient("bed","#e8874e","#a43c2b")}
  ${gradient("tarp","#34938a","#20545d")}
  ${gradient("window","#284458","#80b7ca")}
  <path d="M18 170h406v30H18z" fill="#363342"/>
  <path d="M19 78V31q0-22 32-22h221q30 0 30 23v46" fill="url(#tarp)"/>
  <rect x="7" y="58" width="303" height="112" rx="8" fill="url(#bed)" stroke="#7f3731" stroke-width="5"/>
  <path d="M19 70h280M19 151h280" stroke="#ffd06e" stroke-width="6"/>
  ${[30,85,140,195,250,292].map(x=>`<path d="M${x} 21v141" stroke="#603138" stroke-width="5"/>`).join("")}
  <path d="M315 185V42q0-14 15-14h66q19 0 23 21l20 75v63" fill="url(#cab)" stroke="#a25a2e" stroke-width="4"/>
  <path d="M330 108V47h73l16 61z" fill="url(#window)" stroke="#33374a" stroke-width="5"/>
  <path d="M336 97l37-45h17l-38 45" fill="#fff" opacity=".23"/>
  <path d="M333 126h22m65-32h20V76" stroke="#323647" stroke-width="8" fill="none"/>
  <path d="M312 22h99M318 149h112" stroke="#247a79" stroke-width="11"/>
  <path d="M11 184h28m378 2h27" stroke="#273143" stroke-width="15"/>
  <rect x="418" y="156" width="21" height="15" rx="5" fill="#fff7be"/>
  <path d="M14 132v21" stroke="#f83234" stroke-width="9"/>`);
