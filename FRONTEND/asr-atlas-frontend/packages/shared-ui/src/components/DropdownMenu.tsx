import { useEffect, useRef, useState, type ReactNode } from "react";

export function DropdownMenu({ label, children }: { label: ReactNode; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function close(event: MouseEvent) {
      if (!ref.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  return (
    <div className="ds-dropdown" ref={ref}>
      <button
        type="button"
        className="ds-dropdown__trigger"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        {label}
        <svg aria-hidden="true" viewBox="0 0 20 20">
          <path d="m6 8 4 4 4-4" />
        </svg>
      </button>
      {open ? <div className="ds-dropdown__menu">{children}</div> : null}
    </div>
  );
}
