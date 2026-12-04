import { labels } from "../../constants/labels";

export function Tag({ value }: { value: string }) {
  return <span className="tag">{labels[value] ?? value}</span>;
}
