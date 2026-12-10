import type { DiffFile } from "@/types/audit";

export type FileTreeNode =
  | {
      kind: "dir";
      name: string;
      fullPath: string;
      children: FileTreeNode[];
      fileCount: number;
      findingCount: number;
    }
  | {
      kind: "file";
      name: string;
      fullPath: string;
      file: DiffFile;
      findingCount: number;
    };

export function buildFileTree(
  files: DiffFile[],
  findingsByPath: Map<string, number>,
): FileTreeNode[] {
  type IntermediateDir = { dirs: Record<string, IntermediateDir>; files: DiffFile[] };
  const root: IntermediateDir = { dirs: {}, files: [] };

  for (const file of files) {
    const filePath = file.path ?? file.new_path ?? file.old_path ?? "";
    if (!filePath) continue;
    const parts = filePath.split("/");
    let cur = root;
    for (let i = 0; i < parts.length - 1; i++) {
      const segment = parts[i];
      if (!cur.dirs[segment]) cur.dirs[segment] = { dirs: {}, files: [] };
      cur = cur.dirs[segment];
    }
    cur.files.push(file);
  }

  function convert(dir: IntermediateDir, parentPath = ""): FileTreeNode[] {
    const result: FileTreeNode[] = [];
    const dirEntries = Object.entries(dir.dirs).sort(([a], [b]) => a.localeCompare(b));

    for (const [dName, initialSub] of dirEntries) {
      let sub = initialSub;
      let combinedPath = parentPath ? `${parentPath}/${dName}` : dName;
      let displayName = dName;
      while (Object.keys(sub.dirs).length === 1 && sub.files.length === 0) {
        const nextKey = Object.keys(sub.dirs)[0];
        displayName += `/${nextKey}`;
        combinedPath += `/${nextKey}`;
        sub = sub.dirs[nextKey];
      }
      const children = convert(sub, combinedPath);
      const fileCount = children.reduce(
        (acc, child) => acc + (child.kind === "file" ? 1 : child.fileCount),
        0,
      );
      const findingCount = children.reduce((acc, child) => acc + child.findingCount, 0);
      result.push({
        kind: "dir",
        name: displayName,
        fullPath: combinedPath,
        children,
        fileCount,
        findingCount,
      });
    }

    const fileEntries = [...dir.files].sort((a, b) =>
      (a.path ?? "").localeCompare(b.path ?? ""),
    );
    for (const file of fileEntries) {
      const filePath = file.path ?? file.new_path ?? file.old_path ?? "";
      const parts = filePath.split("/");
      result.push({
        kind: "file",
        name: parts[parts.length - 1],
        fullPath: filePath,
        file,
        findingCount: findingsByPath.get(filePath) ?? 0,
      });
    }
    return result;
  }

  return convert(root);
}
