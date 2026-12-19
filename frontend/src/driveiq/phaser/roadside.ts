import { gradient, shop, svg, tree } from "./street";

const colors = gradient("leaf","#b0cc65","#569656","#286950")
  + gradient("glass","#254452","#749cab")
  + gradient("sky","#9bd9ee","#ffe3a8")
  + gradient("road","#525569","#717682").replace('y2="1"', 'gradientUnits="userSpaceOnUse" y1="365" y2="621"');

function building(label: string, x: number, color: string) {
  return `<g transform="translate(${x} 0)">
    <rect x="0" y="53" width="419" height="292" rx="12" fill="${color}"/>
    <path d="M0 56h418M0 158h418" stroke="#fff1c5" stroke-width="14"/>
    <path d="M26 109h373M26 262h119m124 0h125" stroke="url(#glass)" stroke-linecap="butt" stroke-width="53" stroke-dasharray="51 20"/>
    <rect x="159" y="234" rx="6" width="98" height="111" fill="url(#glass)"/>
    <path d="M210 238v107" stroke="#ddd6bc" stroke-width="5"/>
    <text x="209" y="207" font-size="37" font-weight="bold" font-family="Arial" text-anchor="middle" fill="#243a4e">${label}</text>
  </g>`;
}

export function elevation(id: number, x: number) {
  const u = Math.max(0, Math.min(1,(x - 688)/592));
  if (id === 11) return 103 * u * u;
  if (id === 12) return -x * .085;
  if (id === 41) return -18 * Math.exp(-(((x-752)/55) ** 2));
  return 0;
}

function scenery(id: number) {
  if (id === 12) return `<path d="M0 0h1280v254L0 370" fill="#ab6743"/>
    ${Array.from({length:9},(_,i)=>`<path transform="translate(${155*i} ${-14*i})" d="M0 350l39-248 46-62 72 18-2 170-49 112" fill="${i%2?"#cf8955":"#e5a56e"}"/>`).join("")}
    <path d="M910 262l20-38 36 9 12 33m36-151 22-43 33 24-14 34" fill="#7a4737"/>`;
  if (id === 13 || id === 42) return building("SCHOOL",812,"#ffcd71") + tree(1248,.84);
  if (id === 20 || id === 22) return building("HOSPITAL",826,"#e3ede1") + '<path d="M1034 70v78m-39-39h78" stroke="#c64335" stroke-width="21"/>';
  if (id === 15) return `<path d="M730 154h430l104 566H664z" fill="#67b4be"/>
    <path d="M806 210h103m81 68h84M768 668h120m120 22h130" stroke="#b0e0d2" stroke-width="12"/>`;
  if (id === 25) return `<rect x="860" y="129" width="389" height="53" rx="10" fill="#27675f"/>
    <path d="M908 186v167m296-167v167" stroke="#b9d9c9" stroke-width="30"/>
    <rect x="932" y="239" width="114" height="125" rx="8" fill="#fdc044"/>
    <rect x="942" y="251" width="94" height="66" rx="7" fill="url(#glass)"/>
    <text x="1050" y="167" font-family="Arial" font-weight="bold" font-size="35" text-anchor="middle" fill="white">FASTag</text>`;
  if ([11,14,24,44].includes(id)) return tree(923,.86) + tree(1252,.72);
  if (id === 17 || id === 21) return shop(960,72,"Chai House","#ffca91","#ad4431",["#ffe5a5","#e69b39"]);
  return tree(850,.56) + shop(962,58,"Market","#ffc17b","#276e67",["#98ce84","#fce7ad","#f57346"]);
}

export function road(id: number) {
  const rail = id === 14 || id === 44;
  const junction = id === 17 || id === 21;
  const path = id === 11 ? "M0 493H688Q984 493 1280 596" : id===12 ? "M0 493L1280 384" : "M0 493H1280";
  const side = id===41 ? "M0 493H1280" : path;
  const surroundings = `${colors}
    <rect width="1280" height="720" fill="#9db969"/>
    <path d="M0 0H1280V183Q1049 52 813 154T421 134T0 187" fill="url(#sky)"/>
    <circle cx="453" cy="93" r="54" fill="#fff4bf"/>
    <path d="M0 303Q231 96 480 260T951 219T1280 226V720H0" fill="#77a663"/>
    ${shop(98,78,"Kirana","#f7ab71","#206963",["#ffe694","#fa8351","#96ca88"])}
    ${tree(35,.99)}${tree(413,.79)}${scenery(id)}
    ${junction?'<path d="M717 147H863L990 562H640" fill="#5f6270"/><path d="M782 177L818 390" stroke="#fff4d7" stroke-dasharray="27 21" stroke-width="6"/>':""}
    ${id===27?'<path d="M522 402L784 301h353l143 102" fill="#505468"/>':""}
    <g fill="none">
      <path d="${path}" stroke="#dbac7f" stroke-width="302"/>
      <path d="${path}" stroke="url(#road)" stroke-width="258"/>
      <path d="${side}" stroke="#fff4d7" stroke-width="7" stroke-dasharray="72 57"/>
      <path d="${path}" transform="translate(0 115)" stroke="#ffce72" stroke-width="5"/>
      <path d="${path}" transform="translate(0 -115)" stroke="#ffce72" stroke-width="5"/>
    </g>
    ${junction?'<path d="M687 398l-28 85" stroke="white" stroke-width="10"/>':""}
    ${rail ? `<path d="M795 36L895 720M865 36L965 720" stroke="#3a3944" stroke-width="15"/>
      <path d="M795 36L895 720M865 36L965 720" stroke="#c6c1b1" stroke-width="6"/>
      <path d="M701 381v104" stroke="white" stroke-width="11"/>`:""}
    ${id===15?'<path d="M727 366h436M727 613h436" stroke="#e8c4a6" stroke-width="34"/><path d="M727 366h436M727 613h436" stroke="#403844" stroke-width="32" stroke-dasharray="31 34"/>':""}
    ${id===24?'<path d="M719 493h570" stroke="#f4de95" stroke-width="33"/><path d="M719 493h570" stroke="#434045" stroke-width="32" stroke-dasharray="44 44"/>':""}
    ${id===41?'<path d="M687 482q53-52 116 0v-91q-50-40-116 0z" fill="#34343c"/><path d="M697 461q47-42 94 0m-94-36q47-42 94 0" fill="none" stroke="#ffc44b" stroke-width="14"/>':""}
    ${id===11?tree(1186,1.14):""}
    ${id===20?'<rect x="1095" y="256" width="74" height="78" rx="9" fill="#1f618c"/><text x="1110" y="319" fill="white" font-size="64" font-weight="bold">P</text>':""}`;
  return svg(1280,720,surroundings);
}

export const rain = svg(1400,860,`
  <rect width="1400" height="860" fill="#253b57" opacity=".27"/>
  ${Array.from({length:285},(_,i)=>`<path d="M${(i*787)%1400} ${(i*117)%860}l-10 25" stroke="#e0f7ff" opacity=".53" stroke-width="2"/>`).join("")}`);

export const barrier = svg(234,30,'<rect width="234" height="26" rx="9" fill="#fffad8"/><path d="M10 13h214" stroke="#c84127" stroke-width="24" stroke-dasharray="18 26"/>');
