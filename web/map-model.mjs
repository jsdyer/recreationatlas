// Both inventories cover Canadian locations. Exclude placeholders and swapped axes.
export function located(row) {
  const point = row.point;
  return Array.isArray(point) && point.length === 2 && point.every(Number.isFinite)
    && point[0] >= 41 && point[0] <= 84 && point[1] >= -142 && point[1] <= -52;
}

// Bucket in projected world pixels so panning does not reshuffle groups.
// Check adjacent cells too, so two points on a cell boundary remain selectable.
export function clusters(rows, project, spacing = 44) {
  const cells = new Map(), groups = [];
  for (const row of rows) {
    const { x, y } = project(row.point);
    const col = Math.floor(x / spacing), line = Math.floor(y / spacing);
    let hit;
    for (let i = col - 1; i <= col + 1 && !hit; i++) {
      for (let j = line - 1; j <= line + 1 && !hit; j++) {
        hit = cells.get(i + ',' + j)?.find(g => Math.abs(g.x - x) < spacing && Math.abs(g.y - y) < spacing);
      }
    }
    if (hit) hit.rows.push(row);
    else {
      const group = { x, y, rows: [row] }, key = col + ',' + line;
      groups.push(group);
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push(group);
    }
  }
  return groups;
}
