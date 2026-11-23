import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Props {
  children: string;
  /** "owner/repo" — used to resolve relative image/link paths in READMEs. */
  repo?: string;
}

export default function Markdown({ children, repo }: Props) {
  const resolve = (url: string, raw: boolean) => {
    if (!repo || /^([a-z]+:|#|\/\/)/i.test(url)) return url;
    const path = url.replace(/^\.?\//, "");
    return `https://github.com/${repo}/${raw ? "raw" : "blob"}/HEAD/${path}`;
  };

  return (
    <div className="markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          img: ({ src = "", alt = "" }) => <img src={resolve(src, true)} alt={alt} loading="lazy" />,
          a: ({ href = "", children }) => {
            const url = resolve(href, false);
            const external = /^https?:/.test(url);
            return (
              <a href={url} {...(external ? { target: "_blank", rel: "noreferrer" } : {})}>
                {children}
              </a>
            );
          },
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
