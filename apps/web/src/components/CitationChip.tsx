interface Props {
  page: number;
  label?: string;
  active?: boolean;
  onClick: () => void;
  title?: string;
}

export function CitationChip({ page, label, active, onClick, title }: Props) {
  return (
    <button
      type="button"
      className={`cite-pill ${active ? "active" : ""}`}
      onClick={onClick}
      aria-pressed={active}
      title={title ?? `Inspect PDF page ${page}`}
    >
      {label ?? `[p. ${page}]`}
    </button>
  );
}
