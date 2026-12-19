import { gradient, shop, svg, tree } from "./street";

export const avenue = svg(1280, 1150, `
  ${gradient("leaf", "#a6cd61", "#51935e", "#246558")}
  ${gradient("glass", "#2c4458", "#87abac")}
  ${gradient("road","#515769","#777984")}
  <path d="M0 395h1280v755H0z" fill="#f3c997"/>
  <g transform="translate(0 292) skewY(-8)">
    <path d="M0 106H1280v196H0" fill="#f0aa76"/>
    <g transform="translate(0 -52)">
      ${shop(2,67,"Books","#f5bf77","#296c70",["#d66741","#fae8ba","#88c29e"])}
      ${shop(310,85,"Pharmacy","#ffe0aa","#197863",["#dff8ea","#e9c685","#cf6265"])}
      ${shop(770,90,"Bakery","#f8bc82","#ab4d37",["#efc785","#e09e50","#eedab8"])}
      ${tree(15,.63)}${tree(686,1.02)}${tree(1162,.82)}
    </g>
    <path d="M0 316h1280v378H0z" fill="url(#road)"/>
    <path d="M0 308h1280M0 698h1280" stroke="#fff1cd" stroke-width="15"/>
    <path d="M0 308h1280M0 698h1280" stroke="#2e3945" stroke-width="15" stroke-dasharray="40 40"/>
    <path d="M0 330h1280M0 677h1280" stroke="#ffce67" stroke-width="5"/>
  </g>`);

export const motorcycle = svg(220, 180, `
  ${gradient("steel","#d9edec","#456779")}
  ${gradient("shell","#ffe281","#ef6d24","#b23823")}
  ${gradient("coat","#3aa098","#145a63")}
  <path d="M39 150l45-55 43 53H39l74-20 45-46 29 69" fill="none" stroke="#24384b" stroke-width="10"/>
  <path d="M26 100l62 17 29-21q27-24 41 1l-20 33H85z" fill="#305f95"/>
  <path d="M22 95l68 8 10-5" stroke="#21283c" stroke-width="12" fill="none"/>
  <path d="M36 128q58 30 93 22" stroke="url(#steel)" stroke-width="13" fill="none"/>
  <path d="M142 74l22 9 25 68" stroke="#d2d8d9" stroke-width="8" fill="none"/>
  <path d="M136 72h29l7-20" stroke="#263648" stroke-width="5" fill="none"/>
  <ellipse cx="176" cy="53" rx="10" ry="6" fill="#233949"/>
  <path d="M160 80l19-6 7 20-18 4" fill="#fdf3bb" stroke="#293c54" stroke-width="4"/>
  <path d="M74 88q27-8 55 13l-15 31" stroke="#283654" stroke-width="19" fill="none"/>
  <path d="M109 133l20 5" stroke="#1f2938" stroke-width="12"/>
  <path d="M61 86q0-22 24-50l23 4 5 18-19 37z" fill="url(#coat)" stroke="#154c54" stroke-width="3"/>
  <path d="M98 54l19 21 29-2" stroke="#a86241" stroke-width="12" fill="none"/>
  <path d="M95 51l17 19" stroke="#23857b" stroke-width="17"/>
  <path d="M142 74h10" stroke="#1a2a40" stroke-width="10"/>
  <path d="M89 28l4 17 19-1 7-11" fill="#b46945"/>
  <path d="M80 36Q68 9 97 3q26-3 29 24l-5 14H98l-5-9z" fill="url(#shell)" stroke="#87362a" stroke-width="2"/>
  <path d="M98 16h28l2 15h-21z" fill="#153852"/>
  <path d="M105 19h15" stroke="#89d2e4" stroke-width="3"/>
  <path d="M82 18q4-10 15-10" stroke="#fff0bb" stroke-width="4" fill="none"/>
  <path d="M14 97l11 2" stroke="#ff4a36" stroke-width="8"/>`);
