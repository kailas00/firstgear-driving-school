export const svg = (w: number, h: number, content: string) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" stroke-linejoin="round" stroke-linecap="round">${content}</svg>`;

export const gradient = (id: string, ...colors: string[]) =>
  `<linearGradient id="${id}" x2="0" y2="1">${colors.map((color, i) =>
    `<stop offset="${i / (colors.length - 1)}" stop-color="${color}"/>`).join("")}</linearGradient>`;

const repeat = (count: number, draw: (i: number) => string) =>
  Array.from({ length: count }, (_, i) => draw(i)).join("");

export const skyline = svg(1440, 400, `
  ${gradient("sky", "#92d5e7", "#fff0c6", "#f9d8ab")}
  <path fill="url(#sky)" d="M0 0h1440v400H0z"/>
  <circle cx="897" cy="93" r="62" fill="#fff7c9"/>
  ${[68, 528, 965, 1140].map((x,i) => `<path transform="translate(${x} ${54+i%2*41})"
    fill="white" opacity=".67" d="M0 30q4-23 39-21c16-45 73-44 90-9q35-6 42 22q35-3 38 12H0z"/>`).join("")}
  ${repeat(14, i => `<g transform="translate(${110*i} ${125+Math.sin(i*2)*47})">
    <rect width="118" height="300" rx="5" fill="${i%2 ? "#c5d6c9" : "#aecac6"}"/>
    <path d="M12 0v-13h39V0" fill="#adc7c5"/>
    ${repeat(5, j => `<path d="M14 ${22+j*36}h89" stroke="#809fa6" opacity=".36" stroke-width="19" stroke-dasharray="16 17"/>`)}
  </g>`)}
`);

export function shop(x: number, y: number, name: string, wall: string, accent: string, goods: string[]) {
  return `<g transform="translate(${x} 0)">
    <rect y="${y}" width="307" height="${336-y}" rx="6" fill="${wall}"/>
    <path d="M2 ${y+10}h301" stroke="#a45138" opacity=".32" stroke-width="9"/>
    <path d="M0 ${y}h307" stroke="#fff0c9" stroke-width="12"/>
    ${repeat(3, i => `<g transform="translate(${26+i*94} ${y+30})">
      <rect width="66" height="77" rx="5" fill="#fff1ce"/>
      <rect x="6" y="6" width="54" height="68" rx="3" fill="url(#glass)"/>
      <path d="M33 7v62M6 25h54" stroke="#efce9f" stroke-width="4"/>
    </g>`)}
    <path d="M8 154h290v35H8z" fill="#fff3c9" opacity=".6"/>
    ${repeat(25,i=>`<path d="M${10+i*12} 153v35" stroke="#775953" stroke-width="3"/>`)}
    <path d="M8 153h290" stroke="#775953" stroke-width="5"/>
    <rect y="180" width="307" height="49" rx="6" fill="${accent}"/>
    <text x="154" y="214" text-anchor="middle" font-family="Arial" font-weight="bold" font-size="30" fill="#fff6d9">${name}</text>
    <rect x="14" y="235" width="280" height="101" rx="6" fill="url(#glass)"/>
    ${repeat(2,j=>`<g transform="translate(27 ${266+j*34})">
      ${repeat(8,i=>`<rect x="${i*21}" y="${i%3*2}" width="15" height="21" rx="3" fill="${goods[(i+j)%goods.length]}"/>`)}
      <path d="M0 24h169" stroke="#dea678" stroke-width="5"/></g>`)}
    <path d="M213 241v94h66v-94" fill="#294454" stroke="#efc28e" stroke-width="6"/>
    <path d="M225 252h40v54h-40z" fill="url(#glass)"/>
    ${repeat(14,i=>`<path transform="translate(${22*i} 228)" fill="${i%2?accent:"#fff0c6"}"
      d="M0 0h22v24a11 10 0 0 1-22 0z"/>`)}
    <path d="M0 250h307" stroke="#542e32" opacity=".17" stroke-width="4"/>
  </g>`;
}

export function tree(x: number, scale: number) {
  return `<g transform="translate(${x} 340) scale(${scale})">
    <ellipse rx="73" ry="9" fill="#533d32" opacity=".18"/>
    <path fill="#804637" d="M-19 0Q-6-32-10-95l-51-76 55 54 5-99 10 105 60-62-57 83Q7-32 22 0z"/>
    <path d="M-6-8l5-88" stroke="#ac6943" stroke-width="6"/>
    ${[[-72,-166,53],[62,-177,69],[-14,-204,82],[-50,-234,53],[27,-247,58]].map(([cx,cy,r])=>
      `<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#leaf)"/>
       <path d="M${cx-28} ${cy-23}q9-13 23-14" stroke="#d6e887" stroke-width="9" opacity=".56"/>`).join("")}
  </g>`;
}

export const street = svg(1280, 720, `
  ${gradient("leaf", "#94c964", "#529960", "#267467")}
  ${gradient("glass", "#304659", "#689298")}
  ${gradient("road", "#545769", "#747681")}
  ${gradient("stone", "#f6d6ae", "#e8b993")}
  <path fill="#78a65b" d="M0 258q270-58 518 0t510-11l252 15v85H0z"/>
  <path d="M0 289H1280v59H0z" fill="#e3a77b"/>
  <path d="M0 288h1280" stroke="#ffe4ad" stroke-width="10"/>
  <path d="M0 336h1280v384H0z" fill="url(#stone)"/>
  ${shop(56,55,"Kirana Store","#f6b26f","#197271",["#ffa149","#fae09a","#cb5538"])}
  ${shop(363,77,"Mobile Repair","#f5da9d","#b84a34",["#6896a5","#e1ca8a","#293745"])}
  ${shop(951,48,"Chai Corner","#e79972","#2b6863",["#fff5d1","#cf874c"])}
  ${tree(4,.77)}${tree(865,1.06)}${tree(1280,.7)}
  <path d="M733 342V110q0-34 34-34h43" stroke="#415060" stroke-width="9" fill="none"/>
  <path d="M783 82q8-24 73-8l2 9z" fill="#344453"/><path d="M796 84h51" stroke="#fff7bf" stroke-width="6"/>
  <path d="M711 340h44" stroke="#465366" stroke-width="11"/>
  <path fill="url(#road)" d="M0 378h1280v257H0z"/>
  ${repeat(22,i=>`<path d="M${60*i} 365h60v15h-60zM${60*i} 635h60v17h-60z" fill="${i%2?"#fff3cd":"#373949"}"/>`)}
  <path d="M0 392h1280M0 624h1280" stroke="#ffce72" stroke-width="4"/>
  <path d="M0 507h471m337 0h472" stroke="#eee8df" stroke-width="7" stroke-dasharray="80 50"/>
  <path d="M468 403l36 90m272 27 37 92" stroke="#fff8df" stroke-width="9"/>
  ${repeat(9,i=>`<rect x="${496+i*14}" y="${397+i*25}" width="175" height="15" rx="3" fill="#fff6de"/>`)}
  ${repeat(12,i=>`<path d="M${118*i} 655l-33 65" stroke="#c58b68" opacity=".5" stroke-width="3"/>`)}
  <path d="M0 684h1280" stroke="#d59c76" stroke-width="3"/>
`);
