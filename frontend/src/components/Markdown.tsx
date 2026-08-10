import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/**
 * Renders untrusted markdown safely — no raw HTML (no rehype-raw), GFM enabled.
 * Styling comes from the `.md` rules in index.css.
 */
export const Markdown = ({ children }: { children: string }) => (
  <div className="md text-sm leading-relaxed text-foreground">
    <ReactMarkdown remarkPlugins={[remarkGfm]}>{children}</ReactMarkdown>
  </div>
);
