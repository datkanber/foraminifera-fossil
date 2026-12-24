// The standpoints of a scene form a small net: `go` names the neighbours of each one.

// Walking directions, seen from where the visitor looks, and how far off a way may lie.
export const SIDES = { forward: [0, 80], left: [-90, 50], back: [180, 80], right: [90, 50] };

// -jr A breadth-first search: look at all neighbours, then at their neighbours, and
// so on. `before` remembers from where each standpoint was reached first, so the
// shortest way can be read backwards from the goal.
/** The standpoints on the shortest way from one to another, without the first. Empty when there is none. */
export function route(nodes, from, to) {
  const before = { [from]: null };
  const queue = [from];
  while (queue.length && !(to in before)) {
    const node = queue.shift();
    for (const next of Object.keys(nodes[node].go)) {
      if (next in before) continue;
      before[next] = node;
      queue.push(next);
    }
  }
  const way = [];
  if (to in before) for (let node = to; node !== from; node = before[node]) way.unshift(node);
  return way;
}
