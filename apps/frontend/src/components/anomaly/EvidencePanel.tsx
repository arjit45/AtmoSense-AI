import EvidenceBar from '../charts/EvidenceBar';
import HypothesisScore from '../charts/HypothesisScore';
import { EvidenceAttribution } from '../../types/qcEvent';

export default function EvidencePanel({ attribution }: { attribution?: EvidenceAttribution }) {
  return (
    <div className="p-5 monad-card space-y-4">
      <h3 className="font-serif font-normal text-lg text-[#4b5563]">
        Evidence Chain & Mathematical Attribution
      </h3>
      <EvidenceBar attribution={attribution} />
      <HypothesisScore weatherScore={0.95} faultScore={0.05} confidence={0.90} />
    </div>
  );
}
