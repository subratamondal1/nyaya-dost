import { Orb } from "@/shared/ui/Orb";

type ThinkScreenProps = { readonly status: string };

export function ThinkScreen({ status }: ThinkScreenProps): React.JSX.Element {
  return (
    <section className="screen">
      <div className="orb-wrap">
        <Orb />
      </div>
      <p className="status">{status}</p>
    </section>
  );
}
