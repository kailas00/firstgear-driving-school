import { gradient, svg } from "./street";

export const shadow = svg(360, 42, `
  <radialGradient id="shade"><stop stop-color="#241b32" stop-opacity=".58"/>
  <stop offset="1" stop-color="#241b32" stop-opacity="0"/></radialGradient>
  <ellipse cx="180" cy="21" rx="180" ry="21" fill="url(#shade)"/>`);

export const hatchback = svg(320, 140, `
  ${gradient("paint","#ffad62","#f95829","#c33425","#902435")}
  ${gradient("tint","#24394f","#6f9cad","#b7d7d7")}
  <path fill="#222635" d="M9 86h302v32H9z"/>
  <path d="M9 105V65Q9 56 17 47L38 12Q45 5 68 5h87Q177 5 193 17l56 42q52 7 61 24l6 27q0 8-10 8h-19a36 36 0 0 0-72 0H100a36 36 0 0 0-72 0H14Q4 118 9 105" fill="url(#paint)" stroke="#a73229" stroke-width="2"/>
  <path d="M30 52l18-32q4-7 18-7h89q18 0 30 10l46 35H40q-14 0-10-6" fill="url(#tint)" stroke="#2b3340" stroke-width="5"/>
  <path d="M53 55l41-39h25L78 55zm90 0 39-31 9 7-30 24z" fill="#fff" opacity=".23"/>
  <path d="M122 14l8 43M62 15L53 54" stroke="#293645" stroke-width="8"/>
  <path d="M145 55v-8q0-7 9-7h6v15m36 0q-2-9 9-9l11 9" fill="#314357"/>
  <path d="M132 60l4 43h69l5-37m-106 37h32" fill="none" stroke="#ac372d" stroke-width="1.6"/>
  <path d="M36 65h208q39 4 53 13M48 9h112" stroke="#ffc388" stroke-width="3" fill="none" opacity=".75"/>
  <path d="M30 114a34 34 0 0 1 68 0m119 0a34 34 0 0 1 68 0" stroke="#70283a" stroke-width="7" fill="none"/>
  <path d="M6 111h16m86 4h98m88-4h18" stroke="#343644" stroke-width="9"/>
  <path d="M276 76q22-1 32 8l4 9-21-2q-8-1-15-15" fill="#fff6c3"/>
  <path d="M10 64h20l-7 22H9z" fill="#971832" stroke="#ffaf85" stroke-width="2"/>
  <path d="M106 73h13m24 0h13" stroke="#ffc2a1" stroke-width="5"/>
  <path d="M207 61q-8-21 9-19 14 0 15 11l-7 8z" fill="#313745"/>
  <path d="M207 53q-1-13 12-10 10 1 11 10" fill="#fa5928"/>`);

export const wheel = svg(60, 60, `
  ${gradient("rim","#fcfcf7","#a5a8b5")}
  <circle cx="30" cy="30" r="29" fill="#202132"/>
  <circle cx="30" cy="30" r="19" fill="url(#rim)"/>
  ${Array.from({length: 5}, (_, i) => `<path d="M24 16q6-4 12 0l-4 7h-5z" fill="#424758" transform="rotate(${i*72} 30 30)"/>`).join("")}
  <circle cx="30" cy="30" r="5" fill="#646b7e"/>`);

export const brake = svg(72, 72, `
  <radialGradient id="red"><stop stop-color="#ff2412"/><stop offset="1" stop-color="#ff1000" stop-opacity="0"/></radialGradient>
  <circle cx="36" cy="36" r="36" fill="url(#red)"/>
  <path d="M30 27h16l-6 18H29z" fill="#ff4426" stroke="#ffb692" stroke-width="2"/>`);

export const frames = 40;

// One stride per turn. Positive swing rolls the foot from toe-off to heel strike.
export function woman(frame: number) {
  const phase = frame * Math.PI * 2 / frames;
  const swing = Math.cos(phase);
  const lift = 3 * Math.sin(phase) ** 2;
  const leg = (side: number) => {
    const step = side * swing;
    const airborne = Math.max(0, -side * Math.sin(phase));
    const x = 60 + step * 20;
    const y = 159 - airborne * 10;
    const knee = 62 + step * 10 + airborne * 9;
    return `<path d="M60 91L${knee} 127L${x} ${y}" stroke="${side===1?"#a95336":"#7c382e"}" stroke-width="10" fill="none"/>
      <g transform="translate(${x} ${y}) rotate(${-step*14})">
        <path d="M-5-5h10q2 4 11 6l1 4H-6z" fill="#b96945"/>
        <path d="M-6 5h24M8 4l-3-5" stroke="#42283a" stroke-width="3"/>
      </g>`;
  };
  const arm = (side: number) => `<g transform="translate(60 49) rotate(${side*swing*24})">
    <path d="M0 0Q-4 12-1 27l9 22" fill="none" stroke="${side===1?"#b96544":"#904331"}" stroke-width="10"/>
    <path d="M-7-2Q0-12 7-2L6 17H-9z" fill="#a52d50"/>
    <path d="M-8 16H6M1 42l8-3M2 45l8-3" stroke="#ffca65" stroke-width="3"/>
    <ellipse cx="10" cy="52" rx="5" ry="8" fill="#b96544" transform="rotate(-24 10 52)"/>
  </g>`;
  const spread = Math.abs(swing)*10;
  return svg(120, 170, `
    ${gradient("sari","#ff8c49","#e84443","#a42156")}
    ${gradient("silk","#39b2a3","#197e83","#184767")}
    ${gradient("skin","#e3965c","#ad5438")}
    ${leg(-1)}${leg(1)}
    <g transform="translate(0 ${ -lift })">
      ${arm(-1)}
      <path d="M54 27h13l2 17 9 5-19 12-11-12 6-8z" fill="#aa5237"/>
      <path d="M52 42q7 9 17 1l10 17-5 22H48L45 56z" fill="#b32451"/>
      <path d="M47 78q-10 16-5 35l${-spread-3} 31q22 10 ${42+spread*2} 0L77 91l-5-14z" fill="url(#silk)"/>
      <path d="M59 89l${-9-spread} 54m15-53 1 53m2-57 ${7+spread} 54" stroke="#83ded0" opacity=".42" stroke-width="3"/>
      <path d="M${39-spread} 143q22 11 ${42+spread*2} 0" stroke="#ffc061" stroke-width="5" fill="none"/>
      <path d="M52 41Q35 52 36 75L${20+5*swing} 126l17 4 15-70Q63 83 78 91l-1-24Q68 51 52 41" fill="url(#sari)"/>
      <path d="M23 123l12 3M49 48q13 26 27 37" stroke="#ffcb60" stroke-width="3" fill="none"/>
      ${arm(1)}
      <path d="M48 17q0-14 15-14 13 0 14 15l4 6-4 2q0 13-10 12-19-3-19-21" fill="url(#skin)"/>
      <circle cx="43" cy="23" r="11" fill="#271c31"/>
      <path d="M50 34Q34 10 54 3q19-7 24 11l-10-4q0 8-12 11v10z" fill="#302034"/>
      <path d="M49 14q4-9 15-8" stroke="#654358" stroke-width="3" fill="none"/>
      <circle cx="56" cy="23" r="4" fill="#c8774b"/><circle cx="56" cy="29" r="3" fill="#ffd166"/>
      <path d="M69 17q3-2 5 0" stroke="#422032" stroke-width="1.6" fill="none"/>
      <ellipse cx="73" cy="21" rx="1.6" ry="2.2" fill="#211728"/>
      <path d="M70 30q3 2 6 0" stroke="#8e2631" stroke-width="1.6" fill="none"/>
      <circle cx="76" cy="15" r="1.6" fill="#b11c2b"/>
    </g>`);
}
