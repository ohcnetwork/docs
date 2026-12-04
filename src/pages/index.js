import clsx from 'clsx';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Translate, {translate} from '@docusaurus/Translate';
import Layout from '@theme/Layout';
import Heading from '@theme/Heading';
import ThemedImage from '@theme/ThemedImage';
import styles from './index.module.css';

/** A Lucide icon (Care's icon set) from its SVG children. */
function Icon({children, className}) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true">
      {children}
    </svg>
  );
}

const ArrowRight = (props) => (
  <Icon {...props}>
    <path d="M5 12h14" />
    <path d="m12 5 7 7-7 7" />
  </Icon>
);

const ArrowUpRight = (props) => (
  <Icon {...props}>
    <path d="M7 7h10v10" />
    <path d="M7 17 17 7" />
  </Icon>
);

const FeatureList = [
  {
    title: translate({
      id: 'homepage.feature.fhir.title',
      message: 'FHIR-Native',
    }),
    description: translate({
      id: 'homepage.feature.fhir.description',
      message:
        'Built around FHIR R5, SNOMED CT, LOINC, and open APIs — interoperable by design, not as an afterthought.',
    }),
    // Lucide: network
    icon: (
      <>
        <rect x="16" y="16" width="6" height="6" rx="1" />
        <rect x="2" y="16" width="6" height="6" rx="1" />
        <rect x="9" y="2" width="6" height="6" rx="1" />
        <path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3" />
        <path d="M12 12V8" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.feature.workflows.title',
      message: 'Clinical Workflows',
    }),
    description: translate({
      id: 'homepage.feature.workflows.description',
      message:
        'OP, IP, emergency, labs, pharmacy, billing, tasks, referrals, and care plans — everything a hospital needs.',
    }),
    // Lucide: stethoscope
    icon: (
      <>
        <path d="M11 2v2" />
        <path d="M5 2v2" />
        <path d="M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1" />
        <path d="M8 15a6 6 0 0 0 12 0v-3" />
        <circle cx="20" cy="10" r="2" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.feature.opensource.title',
      message: 'Open Source',
    }),
    description: translate({
      id: 'homepage.feature.opensource.description',
      message:
        'MIT licensed and listed as a Digital Public Good. Deploy, adapt, and scale without vendor lock-in.',
    }),
    // Lucide: globe
    icon: (
      <>
        <circle cx="12" cy="12" r="10" />
        <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20" />
        <path d="M2 12h20" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.feature.extensible.title',
      message: 'Extensible Platform',
    }),
    description: translate({
      id: 'homepage.feature.extensible.description',
      message:
        'CARE Core plus plugins for AI Scribe, imaging, devices, analytics, and national health rails.',
    }),
    // Lucide: blocks
    icon: (
      <>
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <path d="M10 21V8a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-5a1 1 0 0 0-1-1H3" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.feature.rbac.title',
      message: 'Role-Based Access',
    }),
    description: translate({
      id: 'homepage.feature.rbac.description',
      message:
        'Granular permissions, audit trails, and security patterns built for accountable clinical environments.',
    }),
    // Lucide: shield-check
    icon: (
      <>
        <path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" />
        <path d="m9 12 2 2 4-4" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.feature.forms.title',
      message: 'Configurable Forms',
    }),
    description: translate({
      id: 'homepage.feature.forms.description',
      message:
        'Dynamic questionnaires and value sets let clinicians shape workflows without rewriting the core.',
    }),
    // Lucide: clipboard-list
    icon: (
      <>
        <rect x="8" y="2" width="8" height="4" rx="1" />
        <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
        <path d="M12 11h4" />
        <path d="M12 16h4" />
        <path d="M8 11h.01" />
        <path d="M8 16h.01" />
      </>
    ),
  },
];

const QuickLinks = [
  {
    title: translate({
      id: 'homepage.quicklinks.model.title',
      message: 'Documentation model',
    }),
    description: translate({
      id: 'homepage.quicklinks.model.description',
      message: 'How concepts, flows, and playbooks fit together.',
    }),
    to: '/intro',
    // Lucide: layers
    icon: (
      <>
        <path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z" />
        <path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12" />
        <path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.quicklinks.patient.title',
      message: 'Patient (concept)',
    }),
    description: translate({
      id: 'homepage.quicklinks.patient.description',
      message: 'What a patient record is in Care.',
    }),
    to: '/concepts/clinical/patient',
    // Lucide: circle-user-round
    icon: (
      <>
        <path d="M18 20a6 6 0 0 0-12 0" />
        <circle cx="12" cy="10" r="4" />
        <circle cx="12" cy="12" r="10" />
      </>
    ),
  },
  {
    title: translate({
      id: 'homepage.quicklinks.create.title',
      message: 'Register a patient (flow)',
    }),
    description: translate({
      id: 'homepage.quicklinks.create.description',
      message: 'Step-by-step registration in the product.',
    }),
    to: '/flows/clinical/patient/register-patient',
    // Lucide: user-round-plus
    icon: (
      <>
        <path d="M2 21a8 8 0 0 1 13.292-6" />
        <circle cx="10" cy="8" r="5" />
        <path d="M19 16v6" />
        <path d="M22 19h-6" />
      </>
    ),
  },
];

function Feature({title, description, icon}) {
  return (
    <div className={styles.featureCard}>
      <div className={styles.iconTile}>
        <Icon>{icon}</Icon>
      </div>
      <Heading as="h3" className={styles.featureTitle}>
        {title}
      </Heading>
      <p className={styles.featureDescription}>{description}</p>
    </div>
  );
}

function HomepageHeader() {
  return (
    <header className={styles.hero}>
      <div className={styles.heroPattern} aria-hidden="true" />
      <div className={clsx('container', styles.heroInner)}>
        <ThemedImage
          className={styles.heroLogo}
          alt="Care by Open Healthcare Network"
          sources={{
            light: useBaseUrl('/img/care_icon_on_light.svg'),
            dark: useBaseUrl('/img/care_icon_on_dark.svg'),
          }}
        />
        <div className={styles.heroBadge}>
          <span className={styles.heroBadgeDot} aria-hidden="true" />
          <Translate id="homepage.hero.badge">EMR Documentation</Translate>
        </div>
        <Heading as="h1" className={styles.heroTitle}>
          <Translate id="homepage.hero.title">
            The open EMR for modern healthcare
          </Translate>
        </Heading>
        <p className={styles.heroSubtitle}>
          <Translate
            id="homepage.hero.subtitle"
            values={{
              ohcLink: (
                <a href="https://ohc.network" target="_blank" rel="noopener noreferrer">
                  Open Healthcare Network
                </a>
              ),
            }}>
            {
              'CARE is the electronic medical records platform from {ohcLink}. FHIR-native, self-hostable, and built for hospitals, clinics, and public health programs worldwide.'
            }
          </Translate>
        </p>
        <div className={styles.heroButtons}>
          <Link className="button button--primary button--lg" to="/intro">
            <Translate id="homepage.hero.cta.primary">Get Started</Translate>
            <ArrowRight className={styles.buttonIcon} />
          </Link>
          <a
            className="button button--secondary button--lg"
            href="https://ohc.network"
            target="_blank"
            rel="noopener noreferrer">
            Visit ohc.network
            <ArrowUpRight className={styles.buttonIcon} />
          </a>
        </div>
        <dl className={styles.heroStats}>
          <div className={styles.stat}>
            <dt className={styles.statValue}>FHIR R5</dt>
            <dd className={styles.statLabel}>
              <Translate id="homepage.hero.stat.standards">Standards-native</Translate>
            </dd>
          </div>
          <div className={styles.stat}>
            <dt className={styles.statValue}>MIT</dt>
            <dd className={styles.statLabel}>
              <Translate id="homepage.hero.stat.license">Open license</Translate>
            </dd>
          </div>
          <div className={styles.stat}>
            <dt className={styles.statValue}>DPG</dt>
            <dd className={styles.statLabel}>
              <Translate id="homepage.hero.stat.dpg">Verified public good</Translate>
            </dd>
          </div>
        </dl>
      </div>
    </header>
  );
}

function HomepageFeatures() {
  return (
    <section className={styles.section}>
      <div className="container">
        <div className={styles.sectionHeader}>
          <Heading as="h2" className={styles.sectionTitle}>
            <Translate id="homepage.features.title">Built for the field</Translate>
          </Heading>
          <p className={styles.sectionSubtitle}>
            <Translate id="homepage.features.subtitle">
              CARE Core provides reusable primitives for patient records, encounters,
              orders, observations, and more — so implementers can focus on care, not
              infrastructure.
            </Translate>
          </p>
        </div>
        <div className={styles.featureGrid}>
          {FeatureList.map((props) => (
            <Feature key={props.title} {...props} />
          ))}
        </div>
      </div>
    </section>
  );
}

function HomepageQuickLinks() {
  return (
    <section className={clsx(styles.section, styles.sectionSoft)}>
      <div className="container">
        <div className={styles.sectionHeader}>
          <Heading as="h2" className={styles.sectionTitle}>
            <Translate id="homepage.quicklinks.title">Explore the docs</Translate>
          </Heading>
          <p className={styles.sectionSubtitle}>
            <Translate id="homepage.quicklinks.subtitle">
              Everything you need to deploy, configure, and extend CARE.
            </Translate>
          </p>
        </div>
        <div className={styles.linkGrid}>
          {QuickLinks.map(({title, description, to, icon}) => (
            <Link key={title} className={styles.linkCard} to={to}>
              <div className={styles.linkHeader}>
                <div className={styles.iconTile}>
                  <Icon>{icon}</Icon>
                </div>
                <ArrowRight className={styles.linkArrow} />
              </div>
              <Heading as="h3" className={styles.linkTitle}>
                {title}
              </Heading>
              <p className={styles.linkDescription}>{description}</p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}

function HomepageCTA() {
  return (
    <section className={clsx(styles.section, styles.sectionSoft, styles.ctaSection)}>
      <div className="container">
        <div className={styles.ctaCard}>
          <div className={styles.ctaPattern} aria-hidden="true" />
          <div className={styles.ctaContent}>
            <Heading as="h2" className={styles.ctaTitle}>
              <Translate id="homepage.cta.title">
                Ready to build on open healthcare infrastructure?
              </Translate>
            </Heading>
            <p className={styles.ctaText}>
              <Translate id="homepage.cta.text">
                Join governments, hospitals, and developers deploying CARE across
                India and beyond. Start with the documentation or connect with the
                OHC Foundation.
              </Translate>
            </p>
          </div>
          <div className={styles.ctaButtons}>
            <Link className={clsx('button button--lg', styles.ctaPrimary)} to="/intro">
              <Translate id="homepage.cta.docs">Read the docs</Translate>
              <ArrowRight className={styles.buttonIcon} />
            </Link>
            <a
              className={clsx('button button--lg', styles.ctaOutline)}
              href="https://ohc.network"
              target="_blank"
              rel="noopener noreferrer">
              <Translate id="homepage.cta.partner">Partner with OHC</Translate>
              <ArrowUpRight className={styles.buttonIcon} />
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}

export default function Home() {
  return (
    <Layout
      title={translate({id: 'homepage.meta.title', message: 'Care Documentation'})}
      description={translate({
        id: 'homepage.meta.description',
        message:
          'Documentation for Care — the open EMR from Open Healthcare Network. FHIR-native, MIT licensed, and built for real-world healthcare delivery.',
      })}>
      <HomepageHeader />
      <main>
        <HomepageFeatures />
        <HomepageQuickLinks />
        <HomepageCTA />
      </main>
    </Layout>
  );
}
