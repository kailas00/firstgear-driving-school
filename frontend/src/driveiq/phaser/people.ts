import { frames, woman } from "./actors";
import { gradient, svg } from "./street";

export function pedestrian(id: number, frame: number) {
  if (id === 1) return woman(frame);
  const angle = 2 * Math.PI * frame / frames;
  const swing = Math.cos(angle);
  const elder = id === 2;
  const child = id === 3;
  const wave = id === 5;
  const stride = elder ? 13 : child ? 26 : 19;
  const hair = elder ? "#e6e4cf" : "#292435";
  const legs = [-1, 1].map(side => {
    const x = 60 + stride * side * swing;
    const lift = Math.max(0, -side * Math.sin(angle));
    const y = 157 - (child ? 22 : 11) * lift;
    return `<path d="M60 91L${60+(x-60)*.5+9*lift} 126L${x} ${y}" stroke="${side===1?"#364665":"#202d48"}" stroke-width="15" fill="none"/>
      <path d="M${x-6} ${y-4}h12l12 6v6H${x-7}z" fill="#30273b"/>`;
  }).join("");
  return svg(120,170,`${gradient("shirt",child?"#fffdf0":elder?"#ffe299":"#40b9ae",child?"#c0dff1":elder?"#d78141":"#146568")}
    ${legs}
    <g transform="translate(${elder?5:0} ${-3*Math.sin(angle)**2})">
      <path d="M64 51l${swing*14} 46" stroke="#88432d" stroke-width="12"/>
      <path d="M42 96l2-40q2-14 16-14 18 0 19 20l3 34z" fill="url(#shirt)"/>
      <path d="M61 41l9 13 7-11" fill="#fff4dd"/>
      ${child?'<rect x="26" y="49" width="24" height="44" rx="9" fill="#de5031"/><path d="M44 52l32 41" stroke="#263e61" stroke-width="6"/>':""}
      <path d="M53 33v14l14 3 1-17" fill="#a35336"/>
      <path d="M47 20q0-17 17-17t16 18l4 6-5 1q0 17-16 13T47 20" fill="#be6e43"/>
      <path d="M48 33Q33 5 61 2q19-3 21 13L58 13l-5 16z" fill="${hair}"/>
      <circle cx="75" cy="20" r="2.2" fill="#231e2f"/>
      <path d="M69 33h7" stroke="#682d2b" stroke-width="2"/>
      ${elder?'<path d="M56 18h16m-4 11h11" stroke="#544537" stroke-width="3"/><circle cx="75" cy="21" r="6" stroke="#453f43" stroke-width="2" fill="none"/>':""}
      ${wave?'<rect x="68" y="61" width="12" height="22" rx="3" fill="#24263b"/>':""}
      <g transform="translate(51 54) rotate(${wave?0:elder?-8*swing:22*swing})">
        <path d="M0 0l3 25 ${wave?`L${37+6*swing} -13`:elder?"34 6":"9 22"}" fill="none" stroke="#b8633e" stroke-width="12"/>
        <path d="M0 0l2 15" stroke="url(#shirt)" stroke-width="16"/>
        ${elder?`<path d="M34 34q2-10 10 0l${-8*swing} 74" fill="none" stroke="#603524" stroke-width="5"/>`:""}
      </g>
    </g>`);
}

export const night = svg(1280,720,`${gradient("dusk","#0d173b","#263a5d")}
  <path d="M0 0h1280v720H0z" opacity=".7" fill="url(#dusk)"/>
  <circle cx="880" cy="64" r="34" fill="#fff4c6"/>
  <path d="M785 86h72l122 307H641z" fill="#ffedb2" opacity=".25"/>`);
export const beam = svg(255,100,'<path d="M0 48L250 11v87L0 68z" fill="#fff1b5" opacity=".55"/>');
