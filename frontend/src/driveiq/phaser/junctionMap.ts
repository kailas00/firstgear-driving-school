import { gradient, svg } from "./street";

export function overheadCar(color: string, emergency = false) {
  return svg(138,70,`
    ${gradient("paint","#fff4cd",color,color,"#36465a")}
    ${gradient("glass","#688999","#20364c")}
    <rect x="7" y="12" width="129" height="57" rx="22" fill="#172332" opacity=".4"/>
    <rect x="3" y="5" width="129" height="57" rx="20" fill="url(#paint)"/>
    <path d="M24 12h68l18 6v31l-18 6H24L13 47V20z" fill="url(#glass)"/>
    <rect x="34" y="15" width="48" height="37" rx="6" fill="${color}"/>
    <path d="M86 15l16 5-15 26" fill="#cceaff" opacity=".38"/>
    <path d="M8 15v8m0 21v8" stroke="#e53127" stroke-width="7"/>
    <path d="M126 15v8m0 21v8" stroke="#fff5bd" stroke-width="7"/>
    <path d="M89 5v5m0 47v7" stroke="#293947" stroke-width="7"/>
    ${emergency ? '<path d="M50 23v20M40 33h20" stroke="#ef3131" stroke-width="7"/><path d="M76 14v19" stroke="#ff4646" stroke-width="10"/><path d="M76 35v19" stroke="#2984ff" stroke-width="10"/>' : ""}
  `);
}

function canopy(x: number, y: number) {
  return `<g transform="translate(${x} ${y})">
    <ellipse cx="10" cy="13" rx="55" ry="51" fill="#3b572b" opacity=".3"/>
    <circle r="54" fill="url(#leaves)"/>
    <circle cx="-24" cy="-11" r="34" fill="url(#leaves)"/>
    <path d="M-40-25q8-13 19-12" fill="none" stroke="#c1e579" stroke-width="8"/>
  </g>`;
}

export function map(id: number) {
  const circle = id===35 || id===38;
  const merge = id===37;
  const roads = `M-30 360H1310 ${merge?"M290-70Q380 246 779 291":id===34?"M640 360V730":"M640-30V760"}`;
  return svg(1280,720,`
    ${gradient("leaves","#acd96c","#388260")}
    ${gradient("roof","#faac65","#c05e42")}
    <path d="M0 0h1280v720H0z" fill="#aeca79"/>
    ${[[58,42],[841,47],[82,522],[910,510]].map(([x,y])=>`<g transform="translate(${x} ${y})">
      <rect x="12" y="14" width="263" height="128" rx="12" opacity=".26" fill="#5f5329"/>
      <rect width="263" height="128" rx="10" fill="#ffdea8"/>
      <rect x="9" y="9" width="245" height="110" rx="6" fill="url(#roof)"/>
      <path d="M9 9l63 56-63 54m245-110-63 56 63 54M72 65h119" stroke="#fece8b" stroke-width="5" fill="none"/>
      <rect x="193" y="13" width="42" height="41" rx="5" fill="#edede1"/>
      <circle cx="214" cy="33" r="15" fill="#46606b"/>
    </g>`).join("")}
    ${[[32,165],[394,106],[1164,124],[1205,594],[350,618],[47,539],[835,629]].map(([x,y])=>canopy(x,y)).join("")}
    <g fill="none">
      <path d="${roads}" stroke="#ffe0ad" stroke-width="286"/>
      <path d="${roads}" stroke="#535b69" stroke-width="232"/>
      <path d="M0 360h476m328 0h476" stroke="#fff8dc" stroke-width="5" stroke-dasharray="52 43"/>
      ${merge ? '<path d="M0 360h1280" stroke="#fff6e3" stroke-width="5" stroke-dasharray="52 43"/>' :
      `<path d="M640 545v175${id===34?"":"M640 0v172"}" stroke="#fff8dc" stroke-width="6" stroke-dasharray="51 38"/>
      <path d="M535 ${circle?565:503}h90" stroke="#fff9e4" stroke-width="9"/>`}
      <path d="M142 302h96m-21-17 21 17-21 17M1161 421h-96m21-17-21 17 21 17" stroke="#f6edce" stroke-width="9"/>
    </g>
    ${circle ? `<circle cx="640" cy="360" r="215" fill="#535b69"/>
      <circle cx="640" cy="360" r="91" fill="#91ba60" stroke="#ffe3b9" stroke-width="14"/>
      <circle cx="640" cy="360" r="152" fill="none" stroke="#fff8da" stroke-width="4" stroke-dasharray="42 54"/>
      ${canopy(640,360)}` : ""}
  `);
}
