import { gradient, svg } from "./street";

export const dashboard = svg(1280,720,`
  ${gradient("dash","#485265","#152033")}
  <path d="M0 603Q460 538 1280 582V720H0" fill="url(#dash)"/>
  <path d="M0 635q390-47 702-15" stroke="#748798" stroke-width="5" fill="none"/>
  <rect x="92" y="628" width="315" height="51" rx="12" fill="#141f32"/>
  <path d="M105 642h285m-285 13h285m-285 13h285" stroke="#536475" stroke-width="6"/>
  <path d="M644 675Q727 502 921 551t206 124" fill="#1b2537"/>
  ${[815,981].map(x=>`<circle cx="${x}" cy="652" r="64" fill="#112038" stroke="#889cac" stroke-width="6"/>
    <circle cx="${x}" cy="652" r="52" fill="none" stroke="#e1f5f1" stroke-dasharray="4 9" stroke-width="7"/>
    <path d="M${x} 652l-35-25" stroke="#ff643e" stroke-width="5"/>`).join("")}
  <circle cx="895" cy="745" r="219" stroke="#101928" stroke-width="44" fill="none"/>
  <path d="M685 684q37-145 193-157" stroke="#485569" stroke-width="8" fill="none"/>
  <path d="M745 720q138-125 298 0" fill="#374252"/>`);

export const papers = svg(640,330,`
  ${["Driving licence","Registration","Insurance","PUC"].map((title,i)=>`
    <g transform="translate(${12+311*(i%2)} ${8+157*Math.floor(i/2)})">
      <rect y="6" width="298" height="144" rx="15" fill="#172137" opacity=".26"/>
      <rect width="298" height="144" rx="15" fill="#fff9e8"/>
      <rect width="298" height="49" rx="13" fill="${["#166965","#315576","#994b2b","#4c6452"][i]}"/>
      <text x="19" y="34" font-size="29" font-weight="bold" font-family="Arial" fill="white">${title}</text>
      <circle cx="51" cy="92" r="26" fill="#a7cbbb"/>
      <path d="M39 92l10 10 18-23" stroke="#156254" stroke-width="7" fill="none"/>
      <path d="M99 78h159M99 98h135M99 118h63" stroke="#90a6b3" stroke-width="6"/>
    </g>`).join("")}`);

export const fatigue = svg(350,152,`
  <rect x="6" y="6" width="338" height="140" rx="43" fill="#5b392f" stroke="#17283b" stroke-width="12"/>
  <path d="M68 140V80q6-81 110-70 100-5 104 70v60" fill="#bd6945"/>
  <path d="M60 100Q27 1 134 12h86q97-6 67 84l-21-37Q122 60 92 42z" fill="#2c2430"/>
  <path d="M106 83q21-16 45-3m49 0q23-13 45 3" stroke="#422631" stroke-width="9" fill="none"/>
  <path d="M108 105q20 18 39-1m56 0q18 19 39 1" stroke="#392631" stroke-width="7" fill="none"/>
  <path d="M172 95l-5 27h16" fill="none" stroke="#8b422c" stroke-width="5"/>`);

export const fog = svg(1430,720,`${gradient("mist","#e1ecf3","#fffdf5","#a7b4bb")}
  <path d="M0 0h1430v720H0" fill="url(#mist)" opacity=".64"/>
  ${[80,236,397,512].map((y,i)=>`<ellipse cx="${i%2?400:860}" cy="${y}" rx="557" ry="76" fill="#f9fafb" opacity=".26"/>`).join("")}`);
