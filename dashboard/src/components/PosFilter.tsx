export default function PosFilter({
  options,
  value,
  onChange,
}: {
  options: string[];
  value: string;
  onChange: (value: string) => void;
}) {
  if (options.length === 0) return null;
  return (
    <div className="chips" role="group" aria-label="Filter by part of speech">
      <button
        type="button"
        className={value === "" ? "chip chip-active" : "chip"}
        onClick={() => onChange("")}
      >
        All types
      </button>
      {options.map((pos) => (
        <button
          key={pos}
          type="button"
          className={value === pos ? "chip chip-active" : "chip"}
          onClick={() => onChange(value === pos ? "" : pos)}
        >
          {pos}
        </button>
      ))}
    </div>
  );
}
