import { map, overheadCar } from "../junctionMap";
import { glow } from "../fleet";
import { smooth } from "../timeline";
import MainScene, { type Frame } from "./MainScene";

export default class Group7Scene extends MainScene {
  protected artwork() {
    const id = this.scenario.id;
    return { ...super.artwork(), map: map(id), red: overheadCar("#f4592b"),
      traffic: overheadCar(id===38 ? "#fff9e6" : "#329dc0",id===38), light: glow("#278bff") };
  }

  protected build() {
    const { id } = this.scenario;
    this.add.image(0,0,"map").setOrigin(0);
    const learner = this.add.image(0,0,"red");
    const other = this.add.image(0,0,"traffic");
    const beacon = this.add.image(0,0,"light").setVisible(id===38);
    const warn = this.warning();
    const orbit = (car: typeof learner, angle: number) => {
      car.setPosition(640 + 152*Math.cos(angle),360 + 152*Math.sin(angle));
      car.setRotation(angle + Math.PI/2);
    };
    return (p: Frame) => {
      const {approach:a,safe:s,risk:r} = p;
      const go = smooth((s-.44)/.56);
      learner.setPosition(580,710-131*a-675*go-50*r).setAngle(-90);
      if (id===34) {
        other.setPosition(48+330*a+1020*smooth(s/.76)+144*r,303);
        const turn = smooth((go-.23)/.53);
        learner.setAngle(-90+90*turn).setPosition(580+646*go**2,579-277*smooth(go/.68)-153*r);
      } else if (id===35) {
        orbit(other, .08+1.23*a+3.78*s+1.06*r);
        const enter = smooth(go/.34);
        orbit(learner,2.18+2.23*go);
        learner.setPosition(580+(learner.x-580)*enter,676-45*a+(learner.y-631)*enter-20*r)
          .setAngle(-90-48*enter+128*go);
      } else if (id===36) {
        other.setPosition(1220-405*a-950*smooth(s/.8)-143*r,418).setAngle(180);
      } else if (id===37) {
        other.setPosition(35+349*a+1070*smooth(s/.77)+83*r,303);
        learner.setPosition(326+188*a+716*go+68*r,28+176*a+97*smooth(go/.47)+18*r)
          .setAngle(55-30*a-25*go);
      } else {
        const leave = smooth(s/.48);
        const approach = smooth((s-.28)/.72);
        const angle = 1.02+.85*a+.75*leave+.1*r;
        orbit(learner,angle);
        learner.setPosition(learner.x-370*leave**2,learner.y+leave*10).setAngle(180+35*leave);
        other.setPosition(586,811-180*a-386*approach-12*r).setAngle(-90);
        if (approach>0) {
          const entry = smooth(approach/.42);
          orbit(other,2.04+2.4*approach);
          other.setPosition(586+(other.x-586)*entry,631+(other.y-631)*entry);
        }
        beacon.setPosition(other.x,other.y).setAlpha(this.reduced ? .6:.57+.41*Math.sin(this.elapsed*12));
      }
      warn((learner.x+other.x)/2,(learner.y+other.y)/2,p);
    };
  }
}
