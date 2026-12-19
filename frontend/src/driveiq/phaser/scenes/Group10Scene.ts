import { hatchback } from "../actors";
import { dashboard, fatigue, fog, papers } from "../dashboard";
import { glow, mirror } from "../fleet";
import { beam, night } from "../people";
import { road } from "../roadside";
import { front } from "../traffic";
import { motorcycle } from "../urban";
import { smooth } from "../timeline";
import MainScene, { type Frame } from "./MainScene";

export default class Group10Scene extends MainScene {
  protected artwork() {
    return { ...super.artwork(), road: road(45), mirror, dashboard, fatigue, papers, fog,
      motorcycle, beam, night, highlight: glow("#ffc661"), reflection: front("#5cbbdc"),
      blue: hatchback.replace("#ffad62","#cdf2ff").replace("#f95829","#409fc2")
        .replace("#c33425","#1c6191").replace("#902435","#283952") };
  }

  protected build() {
    const { id } = this.scenario;
    this.add.image(0,0,"road").setOrigin(0);
    if (id===47 || id===49) this.add.image(0,0,"night").setOrigin(0);
    const lead = this.vehicle("blue");
    const learner = this.vehicle();
    const rear = this.vehicle("blue");
    const rider = this.vehicle("motorcycle",[39,187],180,220);
    [lead,learner,rear].forEach(car=>car.car.setScale(.67));
    lead.car.setVisible(id===48);
    rear.car.setVisible(id===48 || id===46);
    rider.car.setScale(.67).setVisible(id===50);
    const lights = this.add.image(301,36,"beam").setOrigin(0).setVisible(id===49);
    learner.car.add([lights]);
    const mist = this.add.image(0,0,"fog").setOrigin(0).setVisible(id===49);
    const indicator = this.add.image(18,80,"highlight");
    learner.car.add([indicator]);
    if ([45,47,49].includes(id)) this.add.image(0,0,"dashboard").setOrigin(0);
    const documents = this.add.image(632,263,"papers");
    const inset = this.add.image(1068,115,"mirror");
    const reflection = this.add.image(1068,143,"reflection");
    const eyes = this.add.image(630,124,"fatigue").setVisible(id===47);
    const status = this.add.text(35,32,"",{
      fontFamily:"Arial",fontSize:"28px",fontStyle:"bold",color:"#fff7de",
      backgroundColor:"#203a54",padding:{x:16,y:10},
    });
    const warn = this.warning();
    return (p: Frame) => {
      const {approach:a,safe:s,risk:r} = p;
      let x = 88 + 429*a + 546*s + 148*r;
      let y = 369;
      let message = "";
      if (id===45) {
        x = 12 + 369*smooth(a);
        message = s>0 ? "Documents ready" : "Roadside document check";
      }
      if (id===46) {
        rear.move(-264+634*a+1092*s,497,940*a+1600*s);
        y += 24*r;
        x = 140+377*a+90*s;
        message = s>0 ? "Check over your shoulder" : "";
      }
      if (id===47) {
        x = 29+439*a+234*smooth(s/.81)+321*r;
        y -= 87*smooth(s/.59);
        eyes.setAlpha(1-smooth(s/.64));
        message = s>.78 ? "Resting off the road" : "Feeling drowsy";
      }
      if (id===48) {
        x = 191+247*a+221*s;
        lead.move(615+260*a+418*s,370,600*a+900*s);
        rear.move(-211+385*a+174*s+24*r,370,741*a+864*s,r>.7);
      }
      if (id===49) {
        lights.setScale(1-.24*s,1-.39*s+.36*r);
        lights.setAlpha(.67+.33*s);
        mist.x = this.reduced ? 0 : -119*(1-a+s);
        message = s>0 ? "Dipped beams and fog lamps" : "Fog ahead";
      }
      if (id===50) {
        x = 235+268*a+306*s;
        y += 118*smooth((s-.65)/.32) + 21*r;
        rider.move(30+595*a+893*smooth(s/.68)+44*r,492+6*smooth((s+a*.2)/.55),990*a+1700*s);
      }
      const distance = id===45 || id===47 ? x : x+410*(a+s);
      learner.move(x,y,distance/.67,id===45 || (id===47 && s>0) || r>.7);
      indicator.setVisible(id===50 && s>.53 && s<.97 && (this.reduced || Math.cos(45*s)>0));
      inset.setVisible(id===46 || id===50).setScale(.9+.1*smooth(s/.35));
      reflection.setVisible(id===46).setAlpha(smooth(a/.3)-smooth((a-.64)/.32)).setScale(.32+.31*a);
      documents.setVisible(id===45).setAlpha(smooth(s/.3)).setScale(.8+.2*smooth(s/.3));
      status.setText(message).setVisible(!!message);
      warn(id===48 ? x-16 : x+125, id===46 || id===50 ? 465 : 421,p);
    };
  }
}
