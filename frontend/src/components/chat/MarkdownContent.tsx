import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

interface MarkdownContentProps {
  content: string
}

export function MarkdownContent({
  content,
}: MarkdownContentProps) {
  return (
    <div className="text-sm leading-7 text-ink-800">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => (
            <h2 className="mb-2 mt-4 text-base font-semibold text-ink-950 first:mt-0">
              {children}
            </h2>
          ),
          h2: ({ children }) => (
            <h3 className="mb-2 mt-4 text-[15px] font-semibold text-ink-950 first:mt-0">
              {children}
            </h3>
          ),
          h3: ({ children }) => (
            <h4 className="mb-1.5 mt-3 text-sm font-semibold text-ink-900 first:mt-0">
              {children}
            </h4>
          ),
          h4: ({ children }) => (
            <h5 className="mb-1.5 mt-3 text-sm font-semibold text-ink-900 first:mt-0">
              {children}
            </h5>
          ),
          p: ({ children }) => (
            <p className="my-2 first:mt-0 last:mb-0">
              {children}
            </p>
          ),
          ul: ({ children }) => (
            <ul className="my-2 list-disc space-y-1 pl-5 marker:text-brand-400">
              {children}
            </ul>
          ),
          ol: ({ children }) => (
            <ol className="my-2 list-decimal space-y-1 pl-5 marker:text-brand-400">
              {children}
            </ol>
          ),
          li: ({ children }) => (
            <li className="pl-1">{children}</li>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold text-ink-950">
              {children}
            </strong>
          ),
          em: ({ children }) => (
            <em className="italic text-ink-700">
              {children}
            </em>
          ),
          code: ({
            className,
            children,
            ...props
          }) => {
            const isBlock =
              typeof className === 'string' &&
              className.includes('language-')

            return (
              <code
                className={
                  isBlock
                    ? `font-mono text-xs ${className}`
                    : 'rounded-md bg-brand-50 px-1.5 py-0.5 font-mono text-[12px] text-brand-700'
                }
                {...props}
              >
                {children}
              </code>
            )
          },
          pre: ({ children }) => (
            <pre className="scrollbar-thin my-3 overflow-x-auto rounded-xl border border-line bg-[#fbfaff] p-3 font-mono text-xs leading-6 text-ink-700">
              {children}
            </pre>
          ),
          table: ({ children }) => (
            <div className="scrollbar-thin my-3 overflow-x-auto rounded-xl border border-line">
              <table className="min-w-full border-collapse text-left text-xs">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-[#faf9fe]">
              {children}
            </thead>
          ),
          th: ({ children }) => (
            <th className="whitespace-nowrap border-b border-line px-3 py-2 font-semibold text-ink-600">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="border-b border-line/70 px-3 py-2 align-top text-ink-700">
              {children}
            </td>
          ),
          blockquote: ({ children }) => (
            <blockquote className="my-3 border-l-2 border-brand-300 bg-brand-50/50 px-3 py-2 text-ink-600">
              {children}
            </blockquote>
          ),
          a: ({ children, href }) => (
            <a
              href={href}
              target="_blank"
              rel="noreferrer"
              className="font-medium text-brand-700 underline decoration-brand-300 underline-offset-2"
            >
              {children}
            </a>
          ),
          hr: () => <hr className="my-4 border-line" />,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}
