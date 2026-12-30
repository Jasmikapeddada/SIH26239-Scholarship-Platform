import { Badge } from '../../components/ui';
import {
  schemeStatusLabel,
  schemeStatusTone,
  versionStatusLabel,
  versionStatusTone,
} from './format';

/** Visible status badge; always carries a text label so colour is not the only signal. */
export function SchemeStatusBadge({ status }: { status: string }) {
  return (
    <Badge tone={schemeStatusTone(status)} srLabel="Scheme status">
      {schemeStatusLabel(status)}
    </Badge>
  );
}

export function VersionStatusBadge({ status }: { status: string }) {
  return (
    <Badge tone={versionStatusTone(status)} srLabel="Version status">
      {versionStatusLabel(status)}
    </Badge>
  );
}
