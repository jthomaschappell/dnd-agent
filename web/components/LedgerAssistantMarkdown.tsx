import type { Components } from "react-markdown";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export type LedgerMarkdownVariant = "default" | "corpus";

function buildComponents(variant: LedgerMarkdownVariant): Partial<Components> {
  return {
    p: ({ children }) => (
      <p className="mb-3 text-[var(--color-on-surface)] last:mb-0 [&:first-child]:mt-0">
        {children}
      </p>
    ),
    ul: ({ children }) => (
      <ul className="mb-3 list-disc space-y-1 pl-5 text-[var(--color-on-surface)] last:mb-0">{children}</ul>
    ),
    ol: ({ children }) => (
      <ol className="mb-3 list-decimal space-y-1 pl-5 text-[var(--color-on-surface)] last:mb-0">{children}</ol>
    ),
    li: ({ children }) => <li className="leading-relaxed [&>p]:mb-0">{children}</li>,
    strong: ({ children }) => (
      <strong className="font-semibold text-[var(--color-on-surface)]">{children}</strong>
    ),
    em: ({ children }) => <em className="italic text-[var(--color-on-surface)]">{children}</em>,
    h1: ({ children }) => (
      <h1 className="mb-2 mt-4 font-[family-name:var(--font-display)] text-xl font-semibold first:mt-0">
        {children}
      </h1>
    ),
    h2: ({ children }) => (
      <h2 className="mb-2 mt-4 font-[family-name:var(--font-display)] text-lg font-semibold first:mt-0">
        {children}
      </h2>
    ),
    h3: ({ children }) => (
      <h3 className="mb-2 mt-3 font-[family-name:var(--font-display)] text-base font-semibold first:mt-0">
        {children}
      </h3>
    ),
    blockquote: ({ children }) => (
      <blockquote className="my-3 border-l-2 border-[color-mix(in_srgb,var(--color-tertiary)_55%,transparent)] pl-3 text-[var(--color-muted)] [&_p]:text-[var(--color-muted)]">
        {children}
      </blockquote>
    ),
    hr: () => <hr className="my-4 border-[var(--color-outline-variant)]" />,
    a: ({ href, children }) => {
      if (!href?.trim()) {
        return <span className="text-[var(--color-muted)]">{children}</span>;
      }
      const raw = href.trim();
      const lower = raw.toLowerCase();
      const blocked =
        lower.startsWith("javascript:") ||
        lower.startsWith("vbscript:") ||
        lower.startsWith("data:") ||
        lower.startsWith("file:");
      const allowed =
        !blocked &&
        (lower.startsWith("https://") ||
          lower.startsWith("http://") ||
          lower.startsWith("mailto:") ||
          (raw.startsWith("/") && !raw.startsWith("//")));
      if (!allowed) {
        return <span className="text-[var(--color-muted)]">{children}</span>;
      }
      const external =
        lower.startsWith("http://") || lower.startsWith("https://") || lower.startsWith("mailto:");
      return (
        <a
          href={raw}
          className="text-[var(--color-primary-soft)] underline decoration-[var(--color-outline-variant)] underline-offset-2 transition-colors hover:text-[var(--color-tertiary-soft)]"
          {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
        >
          {children}
        </a>
      );
    },
    code: ({ className, children, ...props }) => {
      const inline = !className;
      return inline ? (
        <code
          className="rounded bg-[var(--color-surface-container-high)] px-1 py-0.5 font-mono text-[0.9em] text-[var(--color-tertiary-soft)]"
          {...props}
        >
          {children}
        </code>
      ) : (
        <code
          className={[className, "block font-mono text-sm leading-relaxed text-[var(--color-on-surface)]"]
            .filter(Boolean)
            .join(" ")}
          {...props}
        >
          {children}
        </code>
      );
    },
    pre: ({ children }) => (
      <pre className="mb-3 overflow-x-auto rounded-md border border-[color-mix(in_srgb,var(--color-outline-variant)_80%,transparent)] bg-[var(--color-surface-container-low)] p-3 text-sm leading-relaxed last:mb-0">
        {children}
      </pre>
    ),
    table: ({ children }) => (
      <div className="mb-3 max-w-full overflow-x-auto last:mb-0">
        <table className="w-full border-collapse text-left text-sm">{children}</table>
      </div>
    ),
    thead: ({ children }) => (
      <thead
        className={
          variant === "corpus"
            ? "bg-[color-mix(in_srgb,var(--color-surface-container)_70%,transparent)]"
            : "border-b border-[var(--color-outline-variant)]"
        }
      >
        {children}
      </thead>
    ),
    th: ({ children }) => (
      <th
        className={
          variant === "corpus"
            ? "px-3 py-2 text-[0.65rem] font-semibold uppercase tracking-[0.12em] text-[var(--color-primary-soft)]"
            : "px-2 py-1.5 font-semibold text-[var(--color-on-surface)]"
        }
      >
        {children}
      </th>
    ),
    tbody: ({ children }) =>
      variant === "corpus" ? (
        <tbody className="[&>tr:nth-child(even)]:bg-[color-mix(in_srgb,var(--color-surface-container-low)_88%,transparent)]">
          {children}
        </tbody>
      ) : (
        <tbody>{children}</tbody>
      ),
    tr: ({ children }) => <tr>{children}</tr>,
    td: ({ children }) => (
      <td
        className={
          variant === "corpus"
            ? "px-3 py-2 align-top text-[var(--color-on-surface)]"
            : "border-t border-[color-mix(in_srgb,var(--color-outline-variant)_60%,transparent)] px-2 py-1.5"
        }
      >
        {children}
      </td>
    ),
  };
}

type Props = {
  text: string;
  /** `corpus`: Manrope body, wider prose, softer table chrome (reference reader). */
  variant?: LedgerMarkdownVariant;
};

export function LedgerAssistantMarkdown({ text, variant = "default" }: Props) {
  const components = buildComponents(variant);
  const wrapClass =
    variant === "corpus"
      ? "max-w-none font-[family-name:var(--font-ui)] text-sm leading-relaxed text-[var(--color-on-surface)]"
      : "max-w-3xl font-[family-name:var(--font-display)] text-base leading-relaxed text-[var(--color-on-surface)]";

  return (
    <div className={wrapClass}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {text}
      </ReactMarkdown>
    </div>
  );
}
