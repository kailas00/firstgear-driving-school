import { hatchback } from "../actors";
import { lorry } from "../country";
import { glow } from "../fleet";
import { road } from "../roadside";
import { svg } from "../street";
import { smooth } from "../timeline";
import MainScene, { type Frame } from "./MainScene";

const crest = (x: number) => -123 * Math.sin(Math.max(0, Math.min(1,(x-300)/1020)) * Math.PI * .8);

export default class Group6Scene extends MainScene {
  protected artwork() {
    const { id } = this.scenario;
    const lanes = id === 33 ? 3 : 2;
    const hump = id === 32;
    const path = Array.from({length:65},(_,i)=>`${i?"L":"M"}${20*i} ${hump?crest(20*i):0}`).join("");
    const width = lanes * 119;
    const base = hump ? 404 : 336;
    const line = (y: number, color: string, weight: number, dash = "") =>
      `<path d="${path}" transform="translate(0 ${base+y})" stroke="${color}" stroke-width="${weight}" stroke-dasharray="${dash || "none"}" fill="none"/>`;
    const lanesArt = svg(1280,720,`
      <path d="M0 340h1280v380H0" fill="#a6b763"/>
      ${line(width/2,"#e7be88",width+32)}
      ${line(width/2,"#575d6f",width)}
      ${line(11,"#ffcd68",5)}${line(width-11,"#ffcd68",5)}
      ${line(119,"#fff6d7",6,hump?"":"67 61")}
      ${lanes===3 ? line(238,"#fff6d7",6,"67 61") : ""}
      ${[30,33].includes(id) ? Array.from({length:lanes},(_,i)=>`<path d="M860 ${base+60+i*119}h84m-26-19 26 19-26 19" stroke="#fff6da" stroke-width="8" fill="none"/>`).join("") : ""}
    `);
    return { ...super.artwork(), street: road(hump?11:28), lanesArt, lorry,
      amber: glow("#ffcc25"), blue: hatchback.replace("#ffad62","#a6dcee").replace("#f95829","#3894bb")
        .replace("#c33425","#284b82").replace("#902435","#18385f") };
  }

  protected build() {
    const { id } = this.scenario;
    this.add.image(0,0,"street").setOrigin(0);
    this.add.image(0,0,"lanesArt").setOrigin(0);
    const learner = this.vehicle();
    const passing = id === 28;
    const other = passing ? this.vehicle("lorry",[70,142,370],232,450) : this.vehicle("blue");
    learner.car.setScale(.64);
    other.car.setScale(passing ? .55 : .61);
    const signal = this.add.image(301,84,"amber");
    other.car.add([signal]);
    const check = this.add.text(34,28,"",{
      fontFamily:"Arial",fontSize:"26px",fontStyle:"bold",color:"#ffffff",
      backgroundColor:"#183b50",padding:{x:19,y:10},
    });
    const warn = this.warning();
    return (p: Frame) => {
      const { approach:a, safe:s, risk:r } = p;
      const drive = a*700 + s*720 + r*231;
      const returnLeft = id===30 || id===33;
      let lane = returnLeft ? 1-smooth((s-.13)/.43) : 0;
      let rearLane = returnLeft ? 1 : smooth((a-.62)/.48);
      let learnerX = 544 + 39*a;
      let rearX = 16 + 215*a;
      let message = "";
      if (passing) {
        const pass = smooth((s-.38)/.44);
        learnerX = 102 + 146*a + 520*pass + 190*r;
        rearX = 589 + 106*a - 382*pass;
        rearLane = 0;
        lane = smooth((s-.19)/.2) - smooth((s-.81)/.19) + r;
        if (s>0 && s<.21) message = "Check mirrors and blind spots";
      } else if (id===32) {
        rearLane = .08 * a;
        learnerX += 224*s;
        rearX += 208*s + 132*r;
        if (s>0) message = "Limited view over crest";
      } else {
        rearLane = returnLeft ? 1 : Math.max(rearLane,smooth((s+.16)/.24));
        rearX += 1120*smooth((s-(returnLeft ? .43:.1))/(returnLeft ? .57:.9)) + 131*r;
        learnerX += 37*s;
        if (!returnLeft) lane = .53*r;
        if (returnLeft && s>0 && s<.36) message = "Check left and signal";
      }
      const place = (car: typeof learner, x:number, row:number, height:number, scale:number) => {
        const y = id===32 ? 498 + crest(x) : 430;
        const angle = id===32 ? Math.atan((crest(x+184)-crest(x))/184) : 0;
        car.car.setRotation(angle);
        car.move(x + height*Math.sin(angle), y + row*119-height*Math.cos(angle), (x+drive)/scale, r>.84);
      };
      place(learner,learnerX,lane,90,.64);
      place(other,rearX,rearLane,passing?128:85,passing ? .55:.61);
      signal.setVisible(!passing && [31,32].includes(id) && (this.reduced || Math.cos(a*25+s*16)>0));
      check.setVisible(!!message).setText(message);
      warn(passing ? learnerX+206 : rearX+201, id===32?428:397+119*rearLane,p);
    };
  }
}
