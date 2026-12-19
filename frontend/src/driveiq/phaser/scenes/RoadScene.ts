import { frames, hatchback } from "../actors";
import { lorry } from "../country";
import { coach } from "../fleet";
import { beam, night, pedestrian } from "../people";
import { barrier, elevation, rain, road } from "../roadside";
import { roadSign } from "../signs";
import { smooth } from "../timeline";
import MainScene, { type Frame } from "./MainScene";

export default abstract class RoadScene extends MainScene {
  protected artwork() {
    const id = this.scenario.id;
    const art = super.artwork();
    art.road = road(id);
    if ((id >= 11 && id <= 27) || id === 42 || id === 44) art.sign = roadSign(id);
    if ([13,42,43].includes(id)) {
      for (let i = 0; i < frames; i++) art["walk"+i] = pedestrian(id===43 ? 2 : 3, i);
    }
    if (id === 19) art.truck = lorry;
    if (id === 27) art.bus = coach;
    if (id === 16 || id === 40) art.rain = rain;
    if (id === 43) Object.assign(art, { night, beam });
    if ([25,44].includes(id)) art.barrier = barrier;
    art.blue = hatchback.replace("#ffad62","#96d8e9").replace("#f95829","#368ca5")
      .replace("#c33425","#195a82").replace("#902435","#13365a");
    return art;
  }

  protected build() {
    const { id } = this.scenario;
    this.add.image(0,0,"road").setOrigin(0);
    if (id === 43) this.add.image(0,0,"night").setOrigin(0);
    const learner = this.vehicle();
    learner.car.setScale(.72);
    if (id === 43) learner.car.add([this.add.image(306,30,"beam").setOrigin(0)]);
    const sign = this.textures.exists("sign") ? this.add.image(616,350,"sign").setOrigin(.5,1) : null;
    const walker = this.textures.exists("walk0") ? this.add.image(0,0,"walk0").setOrigin(.5,1) : null;
    const ahead = id===19 ? this.vehicle("truck",[74,144,374],232,450)
      : id===27 ? this.vehicle("bus",[82,409],220,490) : this.vehicle("blue");
    ahead.car.setVisible([15,16,19,21,27,39,40,48].includes(id));
    ahead.car.setScale(id===15 ? -.62 : .62,.62);
    const gate = this.textures.exists("barrier") ? this.add.image(704,359,"barrier").setOrigin(0,.5) : null;
    const rainLayer = this.textures.exists("rain") ? this.add.image(0,0,"rain").setOrigin(0) : null;
    const warn = this.warning();
    const extra = this.details();

    return (p: Frame) => {
      const { approach:a, safe:s } = p;
      const plan = this.plan(p);
      const x = plan.nose - 230;
      const slope = Math.atan((elevation(id,x+184)-elevation(id,x+46))/138);
      learner.car.setRotation(slope);
      learner.move(x,370 + elevation(id,x+46) - 46*Math.sin(slope) + (plan.lane ?? 0), x/.72, plan.brake);
      sign?.setPosition(617 + 40 * (1-a),id===12 ? 296 : 353)
        .setScale(.68 + (id === 12 ? .2 : .32) * smooth((a-.18)/.74));
      const walk = .14 * a + .86 * smooth(s/.52);
      walker?.setTexture("walk"+Math.floor(walk*frames*4)%frames)
        .setScale(id===43 ? .94 : .74).setPosition(804+walk*172,332+walk*329);

      const isLarge = id===19 || id===27;
      const distance = plan.lead ?? 700 + 144*a + 650*s;
      ahead.move(distance, 469 - (isLarge ? 140 : 87) + (plan.leadLane ?? 0), distance/.62);
      const opens = smooth((s-.26)/.32);
      gate?.setAngle((id===44 ? 10 + 34*smooth(a) : 72) - 125*opens);
      rainLayer?.setPosition(this.reduced ? 0 : -50*(this.elapsed*2%1),this.reduced ? 0 : -130+130*(this.elapsed*2%1));
      extra(p);
      warn(plan.nose + 14,420+(plan.lane ?? 0)+elevation(id,plan.nose),p);
    };
  }

  protected details(): (p: Frame) => void {
    return () => {};
  }

  protected abstract plan(p: Frame): {
    nose: number; brake: boolean; lane?: number; lead?: number; leadLane?: number;
  };
}
