const bind = (value, env) => {
  if (value && typeof value === 'object' && typeof value.$param === 'string') return env[value.$param];
  return value;
};

export function expandTree(root, templates, defaults = {}, keepSlots = false) {
  function expand(node, env = {}, slots = {}, stack = []) {
    if (node.t) {
      const template = templates[node.t];
      if (!template?.body) throw new Error('missing template ' + node.t);
      if (stack.includes(node.t)) throw new Error('cyclic template ' + node.t);
      const args = Object.fromEntries(Object.entries(node.args ?? {}).map(([key, value]) => [key, bind(value, env)]));
      const params = {...template.params, ...template.variants?.[args.variant], ...args};
      const fills = Object.fromEntries((node.children ?? []).map(slot => [slot.tag, {nodes: slot.children ?? [], env, slots, stack}]));
      const [body] = expand(template.body, params, fills, [...stack, node.t]);
      if (node.id !== undefined) body.id = node.id;
      if (node.canvasXY) body.canvasXY = node.canvasXY;
      for (const [path, hints] of Object.entries(node.nodeHints ?? {})) {
        let target = body;
        if (path !== '.') for (const step of path.split('/')) target = target?.children?.[Number(step)];
        if (!target) throw new Error('invalid template hint path ' + path + ' in ' + node.t);
        for (const [key, value] of Object.entries(hints)) {
          if (value === null) delete target[key];
          else target[key] = value;
        }
      }
      return [body];
    }
    if (/^slot\d+$/.test(node.tag)) {
      const fill = slots[node.tag];
      if (fill) return fill.nodes.flatMap(child => expand(child, fill.env, fill.slots, fill.stack));
      if (node.children?.length) return node.children.flatMap(child => expand(child, env, slots, stack));
      return keepSlots ? [{tag: node.tag}] : [];
    }
    const {children, ...attrs} = node;
    const result = Object.fromEntries(Object.entries(attrs).map(([key, value]) => [key, bind(value, env)]));
    if (children?.length) result.children = children.flatMap(child => expand(child, env, slots, stack));
    return [result];
  }
  return expand(root, defaults)[0];
}
