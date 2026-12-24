export function bindMarkActivation(root: HTMLElement, onSelect: (markId: string, rowId: string) => void): void {
  const activate = (target: EventTarget | null) => {
    if (!(target instanceof Element)) return;
    const mark = target.closest("[data-mark-id]");
    if (!mark) return;
    const markId = mark.getAttribute("data-mark-id") ?? "";
    const rowId = mark.getAttribute("data-row-id") ?? "";
    if (markId) onSelect(markId, rowId);
  };
  root.addEventListener("click", (e) => activate(e.target));
  root.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      activate(e.target);
    }
  });
}
