import { labels } from "../../constants/labels";

export function Status({ value }: { value: string }) {
  return <span className={`status ${value}`}>{labels[value] ?? value}</span>;
}
