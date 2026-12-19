import { gradient, svg } from "./street";

export const coach = svg(490, 220, `
  ${gradient("bus","#ffe39a","#ffb443","#d55931")}
  ${gradient("pane","#203449","#6493a4")}
  <rect x="6" y="10" width="478" height="185" rx="25" fill="url(#bus)"/>
  <rect x="24" y="29" width="441" height="81" rx="8" fill="url(#pane)"/>
  <path d="M82 31v77m61-77v77m61-77v77m61-77v77m61-77v77m61-77v77" stroke="#e2a14f" stroke-width="7"/>
  <path d="M17 145h457" stroke="#ffefc4" stroke-width="30"/>
  <text x="240" y="153" text-anchor="middle" font-family="Arial" font-weight="bold" font-size="23" fill="#963926">CITY BUS</text>
  <path d="M28 190h432" stroke="#453449" stroke-width="11"/>
  <path d="M12 137v19" stroke="#b3262e" stroke-width="12"/>
  <path d="M472 135v19" stroke="#fff8cd" stroke-width="12"/>`);

export const rescue = svg(430, 204, `
  ${gradient("van","#fffef3","#fdf8e7","#c6d7da")}
  ${gradient("pane","#274764","#88b2bf")}
  <path d="M8 170V43q0-23 23-23h245q31 0 45 19l48 61q51 3 53 61v13q0 12-18 12H23q-15 0-15-12" fill="url(#van)" stroke="#687887" stroke-width="2"/>
  <rect x="24" y="37" width="214" height="79" rx="10" fill="url(#pane)"/>
  <path d="M267 99V40h29q10 0 19 14l33 45z" fill="url(#pane)"/>
  <path d="M277 92l32-41 8 13-21 28z" fill="white" opacity=".36"/>
  <path d="M11 133h404" stroke="#dd3538" stroke-width="17"/>
  <path d="M12 149h398" stroke="#ffb62b" stroke-width="5"/>
  <circle cx="67" cy="76" r="29" fill="#fff9ed"/>
  <path d="M67 59v34M50 76h34" stroke="#d8363c" stroke-width="12"/>
  <text x="103" y="83" font-family="Arial" font-weight="bold" font-size="19" fill="white">AMBULANCE</text>
  <path d="M241 15h31" stroke="#f8373e" stroke-width="17"/><path d="M277 15h31" stroke="#1363e0" stroke-width="17"/>
  <path d="M400 121h16" stroke="#fff8c7" stroke-width="11"/>
  <path d="M15 175h397" stroke="#253446" stroke-width="11"/>
  <path d="M383 106h-26" stroke="#303c4c" stroke-width="12"/>`);

export const scooter = svg(190, 180, `
  ${gradient("bike","#b3ebdc","#218781")}
  <path d="M18 150q-12-45 31-46h42l23 29 21-56 16 5 20 63-35-5-9 18H30z" fill="url(#bike)"/>
  <path d="M36 103h54m53-17-15-17" stroke="#292f44" stroke-width="12"/>
  <path d="M65 93l42 11 10 27h12" stroke="#243858" stroke-width="17" fill="none"/>
  <path d="M52 95L63 49q6-14 24-5l6 50z" fill="#fb853c"/>
  <path d="M79 54l21 23 31-6" stroke="#ac583b" stroke-width="11" fill="none"/>
  <circle cx="81" cy="26" r="17" fill="#b46542"/>
  <path d="M64 39Q48 6 80 4q21 0 23 19H83v16z" fill="#20364e"/>
  <path d="M86 22h16" stroke="#8ec3cf" stroke-width="7"/>
  <circle cx="151" cy="82" r="9" fill="#fff7cb"/>`);

export const mirror = svg(304, 166, `
  ${gradient("reflection","#94dcf1","#ffedcb")}
  <rect x="5" y="5" width="294" height="156" rx="41" fill="url(#reflection)" stroke="#192d40" stroke-width="10"/>
  <path d="M15 88h274v29q0 36-37 36H51q-36 0-36-36" fill="#586379"/>
  <path d="M41 148l78-60m141 60-74-60" stroke="#fff4d5" stroke-width="4" stroke-dasharray="15 13"/>
  <text x="152" y="39" font-family="Arial" font-size="20" font-weight="bold" fill="#173451" text-anchor="middle">RIGHT MIRROR</text>`);

export function glow(color: string) {
  return svg(108, 108, `<radialGradient id="g"><stop stop-color="${color}"/>
    <stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient>
    <circle cx="54" cy="54" r="54" fill="url(#g)"/>`);
}

export const rear = svg(68, 120, `
      <path d="M6 89V54L33 8l32 6-29 49v49L9 103z" fill="#ac302a"/>
      <path d="M12 53L35 14l23 4-22 39z" fill="#405063"/>
      <path d="M12 89l18 6" stroke="#ffd16c" stroke-width="7"/>
      <path d="M10 61v13" stroke="#ff4736" stroke-width="8"/>
      <path d="M5 99l33 13" stroke="#393241" stroke-width="9"/>`);
