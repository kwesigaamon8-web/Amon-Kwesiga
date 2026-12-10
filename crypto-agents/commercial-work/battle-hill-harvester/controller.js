// B1/B2 Hill Harvester — Season 3 candidate, isolated test branch.
// Built from the owner's existing controller and the public s3.0.1 rules.
// Test branch only: not uploaded to battle.training or submitted to any bounty.
const FP = 65536;
const FULL_TURN = 4096;
const TAU = Math.PI * 2;
const INF = 0x3fffffff;

let mapData = null;
let rulesData = null;
let mySide = 0;
let width = 0;
let height = 0;
let objectiveFields = [];
let objectiveDefs = [];
const memory = Object.create(null);

function distance(a, b, c, d) {
  return Math.hypot(c - a, d - b);
}

function aim(x, y, tx, ty) {
  return (Math.round(Math.atan2(ty - y, tx - x) * FULL_TURN / TAU) + FULL_TURN) & 4095;
}

function angleDiff(from, to) {
  return ((to - from + 6144) & 4095) - 2048;
}

function tileXY(x, y) {
  return [Math.floor(x / FP), Math.floor(y / FP)];
}

function indexOf(x, y) {
  return y * width + x;
}

function inBounds(x, y) {
  return x >= 0 && y >= 0 && x < width && y < height;
}

function passable(x, y) {
  if (!inBounds(x, y) || !mapData || !rulesData) return false;
  const terrain = mapData.terrain[indexOf(x, y)];
  return (rulesData.terrainSpeed?.[terrain] ?? 0) > 0;
}

function nearestPassable(x, y) {
  if (passable(x, y)) return [x, y];
  for (let radius = 1; radius <= 4; radius++) {
    for (let dy = -radius; dy <= radius; dy++) {
      for (let dx = -radius; dx <= radius; dx++) {
        if (Math.abs(dx) !== radius && Math.abs(dy) !== radius) continue;
        if (passable(x + dx, y + dy)) return [x + dx, y + dy];
      }
    }
  }
  return null;
}

// Four-connected distance field. This avoids the old controller's short
// angular fan, which could repeatedly drive into Season 3 class-8 buildings.
function buildDistanceField(point) {
  const size = width * height;
  const field = new Int32Array(size);
  field.fill(-1);
  const [gx, gy] = tileXY(point.x, point.y);
  const start = nearestPassable(gx, gy);
  if (!start) return field;

  const queue = new Int32Array(size);
  let head = 0;
  let tail = 0;
  const startIndex = indexOf(start[0], start[1]);
  field[startIndex] = 0;
  queue[tail++] = startIndex;

  const dxs = [1, 0, -1, 0];
  const dys = [0, 1, 0, -1];
  while (head < tail) {
    const current = queue[head++];
    const x = current % width;
    const y = (current / width) | 0;
    const nextDistance = field[current] + 1;
    for (let k = 0; k < 4; k++) {
      const nx = x + dxs[k];
      const ny = y + dys[k];
      if (!passable(nx, ny)) continue;
      const ni = indexOf(nx, ny);
      if (field[ni] !== -1) continue;
      field[ni] = nextDistance;
      queue[tail++] = ni;
    }
  }
  return field;
}

function rebuildFields(points) {
  objectiveDefs = Array.isArray(points) ? points.slice() : [];
  objectiveFields = objectiveDefs.map(buildDistanceField);
}

function isCentreObjective(point) {
  if (point?.centre === true || point?.kind === 'centre' || point?.type === 'centre') return true;
  const weight = point?.weight || 1;
  // The bridge mid-span is the weight-3 centre; city secondary plazas can
  // also weigh 3 but are available from tick 0. Nature centres use centreWeight.
  if (mapData?.family === 'bridge') return weight >= 3;
  const centreWeight = Number.isFinite(rulesData?.objectives?.centreWeight)
    ? rulesData.objectives.centreWeight : 4;
  return weight >= centreWeight;
}

function isObjectiveOpen(point, tick) {
  if (!point || point.locked === true || point.state === 'locked') return false;
  const opensAt = Number.isFinite(rulesData?.objectives?.centreOpensAt)
    ? rulesData.objectives.centreOpensAt : 500;
  return !isCentreObjective(point) || tick >= opensAt;
}

function objectiveScore(point, unit, tick) {
  const d = distance(unit.x, unit.y, point.x, point.y) / FP;
  const weight = point.weight || 1;
  const heldByUs = point.owner === mySide && point.state === 'held';
  const enemyOwned = point.owner !== null && point.owner !== undefined && point.owner !== mySide;
  let score = weight * 100 - d * 3;
  if (enemyOwned) score += 45;
  if (point.state === 'contested') score += 24;
  if (heldByUs) score -= 110;
  if (unit.kind === 'apc') score += 18;
  if (unit.kind === 'scout' && enemyOwned) score += 12;
  return score;
}

function chooseObjective(unit, points, tick, reserved, allowReserved = false) {
  let bestIndex = -1;
  let bestScore = -Infinity;
  for (let i = 0; i < points.length; i++) {
    const point = points[i];
    if (!isObjectiveOpen(point, tick)) continue;
    if (!allowReserved && reserved.has(i)) continue;
    const score = objectiveScore(point, unit, tick);
    if (score > bestScore) {
      bestScore = score;
      bestIndex = i;
    }
  }
  if (bestIndex < 0 && !allowReserved) return chooseObjective(unit, points, tick, reserved, true);
  return bestIndex;
}

function assignObjectives(units, points, tick) {
  const goals = Object.create(null);
  const reserved = new Set();
  const apcs = units.filter(u => u.alive && u.kind === 'apc').sort((a, b) => a.id - b.id);
  for (const unit of apcs) {
    const index = chooseObjective(unit, points, tick, reserved);
    if (index >= 0) {
      goals[unit.id] = index;
      reserved.add(index);
    }
  }
  const scouts = units.filter(u => u.alive && u.kind === 'scout').sort((a, b) => a.id - b.id);
  for (const unit of scouts) {
    const index = chooseObjective(unit, points, tick, reserved);
    if (index >= 0) {
      goals[unit.id] = index;
      reserved.add(index);
    }
  }
  for (const unit of units) {
    if (!unit.alive || goals[unit.id] !== undefined) continue;
    const index = chooseObjective(unit, points, tick, reserved);
    if (index >= 0) goals[unit.id] = index;
  }
  return goals;
}

function nextWaypoint(unit, goalIndex, points) {
  const point = points[goalIndex];
  const field = objectiveFields[goalIndex];
  if (!point || !field) return point || { x: width * FP / 2, y: height * FP / 2 };
  const [cx, cy] = tileXY(unit.x, unit.y);
  if (!inBounds(cx, cy)) return point;
  const currentIndex = indexOf(cx, cy);
  const currentDistance = field[currentIndex];
  if (currentDistance < 0 || currentDistance <= 0) return point;

  const memoryEntry = memory[unit.id] || (memory[unit.id] = { tile: '', stuck: 0, lastDir: -1 });
  const tileKey = String(cx) + ',' + String(cy);
  if (memoryEntry.tile === tileKey && unit.blocked) memoryEntry.stuck++;
  else if (memoryEntry.tile !== tileKey) memoryEntry.stuck = 0;
  memoryEntry.tile = tileKey;

  const dirs = [
    { dx: 1, dy: 0, dir: 0 },
    { dx: 0, dy: 1, dir: 1 },
    { dx: -1, dy: 0, dir: 2 },
    { dx: 0, dy: -1, dir: 3 }
  ];
  const candidates = [];
  for (const d of dirs) {
    const nx = cx + d.dx;
    const ny = cy + d.dy;
    if (!passable(nx, ny)) continue;
    const ni = indexOf(nx, ny);
    const nd = field[ni];
    if (nd < 0 || nd >= currentDistance) continue;
    const terrain = mapData.terrain[ni];
    const speed = rulesData.terrainSpeed?.[terrain] ?? 1;
    // Hop count remains the primary route criterion; terrain speed only breaks
    // equal-length choices so roads win ties without a costly weighted search.
    let cost = nd * 10000 + Math.round(1000 * FP / Math.max(1, speed));
    if ((unit.blocked || memoryEntry.stuck >= 3) && d.dir === memoryEntry.lastDir) cost += 1000;
    candidates.push({ x: nx, y: ny, dir: d.dir, cost });
  }
  candidates.sort((a, b) => a.cost - b.cost || a.dir - b.dir);
  if (!candidates.length) return point;
  const chosen = candidates[0];
  memoryEntry.lastDir = chosen.dir;
  return { x: (chosen.x + 0.5) * FP, y: (chosen.y + 0.5) * FP };
}

function movementOrder(unit, target, spec) {
  const wanted = aim(unit.x, unit.y, target.x, target.y);
  const delta = angleDiff(unit.heading, wanted);
  const abs = Math.abs(delta);
  const steer = Math.max(-FP, Math.min(FP, Math.round(delta * FP / Math.max(1, spec.turnRate || 24))));
  const throttle = abs > 850 ? Math.round(FP * 0.28) : abs > 450 ? Math.round(FP * 0.62) : FP;
  return { steer, throttle };
}

function targetWeapon(spec, unit, contact) {
  const isDrone = contact.kind === 'drone';
  const main = spec.gun;
  const secondary = spec.secondary;
  if (main && main.mode && main.mode !== 'none' && (!isDrone || main.antiAir === true || unit.kind === 'missile')) return 'main';
  if (secondary && secondary.mode && secondary.mode !== 'none' && (!isDrone || secondary.antiAir === true)) return 'secondary';
  return null;
}

function canUnitUseContact(unit, contact, weapon) {
  // Direct-fire hulls need their own line of sight. Indirect artillery and
  // lock-on missiles use the squad data link: any friendly observer can spot.
  if (!Array.isArray(contact.seenBy)) return true;
  if (weapon?.mode === 'indirect' || weapon?.lockTicks || unit.kind === 'missile') return contact.seenBy.length > 0;
  return contact.seenBy.includes(unit.id);
}

function friendlyBlocksDirectShot(shooter, contact, ownUnits, weapon) {
  // Season 3 has friendly fire: direct shells hit allied ground hulls in their
  // line of fire. Missile lock-on is excluded because it is a homing weapon.
  if (weapon?.mode !== 'direct' || weapon.lockTicks || shooter.kind === 'missile') return false;
  const dx = contact.x - shooter.x;
  const dy = contact.y - shooter.y;
  const lengthSq = dx * dx + dy * dy;
  if (lengthSq <= 0) return false;

  for (const ally of ownUnits) {
    if (!ally.alive || ally.id === shooter.id || ally.kind === 'drone') continue;
    const allySpec = rulesData?.units?.[ally.kind];
    if (!allySpec || allySpec.air) continue;
    const ax = ally.x - shooter.x;
    const ay = ally.y - shooter.y;
    const t = (ax * dx + ay * dy) / lengthSq;
    if (t <= 0.02 || t >= 0.98) continue;
    const nearestX = shooter.x + t * dx;
    const nearestY = shooter.y + t * dy;
    const radius = (allySpec.radius || Math.round(FP * 0.55)) + Math.round(FP * 0.12);
    const ox = ally.x - nearestX;
    const oy = ally.y - nearestY;
    if (ox * ox + oy * oy <= radius * radius) return true;
  }
  return false;
}

function findIncomingThreat(unit, incoming) {
  if (!Array.isArray(incoming) || incoming.length === 0) return null;
  const splash = rulesData?.units?.artillery?.gun?.splash || FP * 2;
  const hull = rulesData?.units?.[unit.kind]?.radius || Math.round(FP * 0.55);
  const dangerRadius = splash + hull + Math.round(FP * 0.5);
  let best = null;
  let bestDistance = Infinity;
  for (const shell of incoming) {
    if (!Number.isFinite(shell.x) || !Number.isFinite(shell.y)) continue;
    if (!Number.isFinite(shell.ticks) || shell.ticks < 0 || shell.ticks > 25) continue;
    const d = distance(unit.x, unit.y, shell.x, shell.y);
    if (d > dangerRadius) continue;
    if (!best || shell.ticks < best.ticks || (shell.ticks === best.ticks && d < bestDistance)) {
      best = shell;
      bestDistance = d;
    }
  }
  return best;
}

function chooseEvasionWaypoint(unit, threat) {
  const [cx, cy] = tileXY(unit.x, unit.y);
  const dirs = [
    { dx: 0, dy: -1 }, { dx: 1, dy: 0 },
    { dx: 0, dy: 1 }, { dx: -1, dy: 0 }
  ];
  let best = null;
  let bestDistance = -Infinity;
  for (const dir of dirs) {
    const nx = cx + dir.dx;
    const ny = cy + dir.dy;
    if (!passable(nx, ny)) continue;
    const x = (nx + 0.5) * FP;
    const y = (ny + 0.5) * FP;
    const d = distance(x, y, threat.x, threat.y);
    if (d > bestDistance) {
      bestDistance = d;
      best = { x, y };
    }
  }
  if (best) return best;

  // Enclosed edge case: at least turn away from the predicted impact point.
  let dx = unit.x - threat.x;
  let dy = unit.y - threat.y;
  if (dx === 0 && dy === 0) dx = (unit.id & 1) ? FP : -FP;
  const length = Math.hypot(dx, dy) || 1;
  return { x: unit.x + dx * FP * 4 / length, y: unit.y + dy * FP * 4 / length };
}

function chooseEnemy(unit, spec, contacts, ownUnits) {
  let best = null;
  let bestScore = -Infinity;
  for (const contact of contacts) {
    if (contact.alive === false || typeof contact.x !== 'number' || typeof contact.y !== 'number') continue;
    const weapon = targetWeapon(spec, unit, contact);
    if (!weapon) continue;
    const weaponSpec = weapon === 'main' ? spec.gun : spec.secondary;
    if (!canUnitUseContact(unit, contact, weaponSpec)) continue;
    if (friendlyBlocksDirectShot(unit, contact, ownUnits, weaponSpec)) continue;
    const range = distance(unit.x, unit.y, contact.x, contact.y) / FP;
    const minRange = (weaponSpec.minRange || 0) / FP;
    const maxRange = (weaponSpec.maxRange || 0) / FP;
    const rangeMargin = weaponSpec.lockTicks || weaponSpec.mode === 'lock-on' || weaponSpec.mode === 'indirect' ? 1 : 1.15;
    if (range < minRange || range > maxRange * rangeMargin) continue;
    const threat = ({ mbt: 11, artillery: 12, missile: 10, apc: 9, drone: 7, scout: 6, engineer: 5 })[contact.kind] || 3;
    const score = threat - range * 0.72;
    if (score > bestScore) {
      bestScore = score;
      best = { contact, weapon, range };
    }
  }
  return best;
}

function attackOrder(order, unit, spec, enemy) {
  if (!enemy) return;
  const c = enemy.contact;
  const weapon = enemy.weapon === 'main' ? spec.gun : spec.secondary;
  if (!weapon) return;
  const minRange = (weapon.minRange || 0) / FP;
  const maxRange = (weapon.maxRange || 0) / FP;
  if (enemy.weapon === 'secondary') {
    // The engineer's MG fires along the hull, not through aimAt(). Turn the
    // hull toward the target and fire only once the forward arc is aligned.
    if (unit.kind === 'engineer') {
      const delta = angleDiff(unit.heading, aim(unit.x, unit.y, c.x, c.y));
      order.steer = Math.max(-FP, Math.min(FP, Math.round(delta * FP / Math.max(1, spec.turnRate || 24))));
      order.throttle = 0;
      const aimed = Math.abs(delta) <= (weapon.aimTolerance || 102);
      if (unit.reload2 === 0 && enemy.range >= minRange && enemy.range <= maxRange && aimed) order.fire = true;
    } else if (unit.reload2 === 0 && enemy.range >= minRange && enemy.range <= maxRange) {
      order.fire = true;
    }
    return;
  }
  if (weapon.lockTicks) {
    // Missile lock is independent of aimAt: the target must be sent every tick.
    order.target = c.id;
    if (unit.reload === 0 && enemy.range >= minRange && enemy.range <= maxRange && unit.lockTicks >= weapon.lockTicks) order.fire = true;
    return;
  }
  if (weapon.mode === 'direct') {
    order.aimAt = [c.x, c.y];
    const currentTurret = typeof unit.turret === 'number' ? unit.turret : unit.heading;
    const aimed = Math.abs(angleDiff(currentTurret, aim(unit.x, unit.y, c.x, c.y))) <= (weapon.aimTolerance || 120);
    if (unit.reload === 0 && enemy.range >= minRange && enemy.range <= maxRange && aimed) order.fire = true;
  } else if (weapon.mode === 'indirect') {
    if (unit.reload === 0 && enemy.range >= minRange && enemy.range <= maxRange) order.fire = [c.x, c.y];
  } else if (weapon.mode === 'lock-on') {
    order.target = c.id;
    if (unit.reload === 0 && enemy.range >= minRange && enemy.range <= maxRange && unit.lockTicks >= (weapon.lockTicks || 40)) order.fire = true;
  }
}

globalThis.controller = {
  draft(h) {
    const draft = h.draft;
    if (!draft || !Array.isArray(draft.roster)) return undefined;
    const candidate = ['apc', 'apc', 'mbt', 'scout'];
    const costs = draft.costs || {};
    const cost = candidate.reduce((sum, kind) => sum + (costs[kind] || 999), 0);
    if (cost <= draft.budget && candidate.every(kind => draft.roster.includes(kind))) return candidate;
    const fallback = ['apc', 'mbt', 'engineer', 'scout'];
    const fallbackCost = fallback.reduce((sum, kind) => sum + (costs[kind] || 999), 0);
    return fallbackCost <= draft.budget && fallback.every(kind => draft.roster.includes(kind)) ? fallback : undefined;
  },
  hello(h) {
    mapData = h.map;
    rulesData = h.rules;
    mySide = h.side;
    width = mapData.width;
    height = mapData.height;
    rebuildFields(h.objectives || []);
  },
  tick(o) {
    const units = (o.units || []).filter(u => u.alive);
    const points = Array.isArray(o.objectives) ? o.objectives : objectiveDefs;
    if (points.length !== objectiveFields.length) rebuildFields(points);
    const goals = assignObjectives(units, points, o.tick || 0);
    const contacts = Array.isArray(o.contacts) ? o.contacts : [];
    const orders = [];

    for (const unit of units) {
      const spec = rulesData?.units?.[unit.kind];
      if (!spec) continue;
      const order = { id: unit.id };
      const goalIndex = goals[unit.id];
      const goal = goalIndex === undefined ? { x: width * FP / 2, y: height * FP / 2 } : points[goalIndex];
      const radius = goal?.radius || rulesData?.objectives?.radius || rulesData?.hill?.radius || FP * 6;
      const goalDistance = goal ? distance(unit.x, unit.y, goal.x, goal.y) : Infinity;

      if (o.canMove && goal && goalDistance > radius * 0.9) {
        const waypoint = goalIndex === undefined ? goal : nextWaypoint(unit, goalIndex, points);
        Object.assign(order, movementOrder(unit, waypoint, spec));
      } else {
        order.throttle = 0;
      }

      const enemy = chooseEnemy(unit, spec, contacts, units);
      attackOrder(order, unit, spec, enemy);

      // Incoming artillery warnings arrive only in the final 25 ticks. A
      // short evasive move takes priority over objective travel and hull aim.
      const incomingThreat = o.canMove ? findIncomingThreat(unit, o.incoming) : null;
      if (incomingThreat) {
        Object.assign(order, movementOrder(unit, chooseEvasionWaypoint(unit, incomingThreat), spec));
      }
      orders.push(order);
    }
    return { units: orders };
  }
};