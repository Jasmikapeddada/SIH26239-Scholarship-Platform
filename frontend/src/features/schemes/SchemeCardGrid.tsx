import { Link } from 'react-router-dom';
import type { PublicSchemeSummary } from '../../api/types';
import { Card } from '../../components/ui';
import { textLinkClass } from '../../lib/linkStyles';
import { SchemeStatusBadge } from './badges';
import { guidelineText, sortSchemes } from './format';

export interface SchemeCardGridProps {
  schemes: PublicSchemeSummary[];
  /** Base path for detail links, e.g. `/schemes` or `/student/schemes`. */
  detailBase: string;
  /** Student discovery keeps pending entries non-actionable (no detail link). */
  pendingLinkable?: boolean;
}

/** Catalogue cards shared by the public catalogue and the student scheme discovery page. */
export function SchemeCardGrid({ schemes, detailBase, pendingLinkable = true }: SchemeCardGridProps) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {sortSchemes(schemes).map((scheme) => {
        const active = scheme.status === 'active';
        const link = `${detailBase}/${scheme.code}`;
        return (
          <Card
            key={scheme.code}
            as="article"
            className="flex h-full flex-col"
            aria-labelledby={`scheme-${scheme.code}-name`}
          >
            <div className="flex h-full flex-col">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2
                    id={`scheme-${scheme.code}-name`}
                    className="text-base font-semibold text-ink-900"
                  >
                    {scheme.name}
                  </h2>
                  <p className="mt-1 text-xs text-ink-700">
                    {scheme.short_name} · <span className="font-mono">{scheme.code}</span>
                  </p>
                </div>
                <SchemeStatusBadge status={scheme.status} />
              </div>

              {active ? (
                <>
                  <p className="mt-3 text-sm leading-relaxed text-ink-700">{scheme.description}</p>
                  <dl className="mt-3 space-y-1 text-xs text-ink-700">
                    <div>
                      <dt className="inline font-semibold text-ink-900">Guideline: </dt>
                      <dd className="inline">
                        {guidelineText(scheme.guideline_title, scheme.guideline_date)}
                      </dd>
                    </div>
                    {scheme.academic_level && (
                      <div>
                        <dt className="inline font-semibold text-ink-900">Level: </dt>
                        <dd className="inline">{scheme.academic_level}</dd>
                      </div>
                    )}
                  </dl>
                </>
              ) : (
                <div className="mt-3 space-y-2 text-sm text-ink-700">
                  <p className="font-medium text-ink-900">
                    {scheme.status === 'research_pending'
                      ? 'Research pending — not open for applications'
                      : 'Not open for applications'}
                  </p>
                  <p className="leading-relaxed">
                    {scheme.catalogue_note ??
                      'No verified official guideline has been configured for this entry yet.'}
                  </p>
                </div>
              )}

              <div className="mt-auto pt-4">
                {active || pendingLinkable ? (
                  <Link to={link} className={textLinkClass}>
                    {active ? 'View scheme details' : 'Read the research note'}
                    <span className="sr-only"> for {scheme.name}</span>
                  </Link>
                ) : (
                  <p className="text-xs text-ink-700">
                    This entry becomes available once official guidelines are sourced and verified.
                  </p>
                )}
              </div>
            </div>
          </Card>
        );
      })}
    </div>
  );
}
