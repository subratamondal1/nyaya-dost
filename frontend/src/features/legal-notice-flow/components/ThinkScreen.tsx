import { Orb } from "@/shared/ui/Orb";

type ThinkScreenProps = { readonly status: string };

export function ThinkScreen({ status }: ThinkScreenProps): React.JSX.Element {
  return (
    <section className="screen think-screen">
      <div className="orb-wrap">
        <Orb size={140} speed={1.8} />
      </div>
      <p className="think-status">जाँच हो रही है…</p>
      <p className="think-substatus">{status}</p>
    </section>
  );
}
