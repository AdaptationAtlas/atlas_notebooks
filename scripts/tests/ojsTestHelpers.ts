import { CellParser, parseCell } from "npm:@observablehq/parser@6.1.0";

// Match Observable's free-variable dependencies when exercising notebook cells.
class ModuleParser extends CellParser {
  parseTopLevel(node) {
    node.cells = [];
    while (this.type !== CellParser.acorn.tokTypes.eof) {
      node.cells.push(this.parseCell(this.startNode()));
    }
    this.next();
    return this.finishNode(node, "Program");
  }
}

export function notebookCells(notebook: string, selected: string[]) {
  return [...notebook.matchAll(/```\{ojs\}\n([\s\S]*?)\n```/g)].flatMap(
    (match) => {
      const source = match[1];
      return ModuleParser.parse(source).cells
        .filter((node) => selected.includes(node.id?.name))
        .map((node) => {
          const text = source.slice(node.start, node.end);
          const cell = parseCell(text);
          const dependencies = [
            ...new Set(cell.references.map((ref) => ref.name)),
          ];
          const body = text.slice(cell.body.start, cell.body.end);
          const code = cell.body.type === "BlockStatement"
            ? body.slice(1, -1)
            : `return (${body});`;
          return {
            name: cell.id.name,
            dependencies,
            run: new Function(...dependencies, code),
          };
        });
    },
  );
}
