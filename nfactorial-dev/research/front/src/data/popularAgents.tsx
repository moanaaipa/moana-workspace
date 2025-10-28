import {
  FileText,
  Table,
  Users,
  BarChart2,
  MessageCircle,
  Youtube,
  BookOpen,
  Files,
} from 'lucide-react';

interface Usage {
  trialDays: number;
  trialLimit: string;
  purchaseBlock: string;
  price: number;
}

export interface PopularAgent {
  name: string;
  icon: React.ReactNode;
  link: string;
  usage: Usage;
  description: string;
  features: string[];
  targetAudience: string;
  limitations: string;
  priceId?: string;
}

const popularAgents: PopularAgent[] = [
  // {
  //   name: 'Data Analyst',
  //   icon: <Users />,
  //   link: '/',
  //   usage: {
  //     trialDays: 0,
  //     trialLimit: '0 chat messages',
  //     purchaseBlock: '200 chat messages',
  //     price: 99.99,
  //   },
  //   description:
  //     'Talk to your Excel and SQL data. React out to support@nfactorial.dev for SQL data connection.',
  //   features: [
  //     'Advanced text-to-SQL query processing',
  //     'Execution planner with step-by-step breakdown',
  //     'Data visualization for key insights',
  //     'Export query results and visualized reports',
  //   ],
  //   targetAudience:
  //     'Data analysts, accountants, and companies seeking data-driven insights into the Kazakhstan IT talent market.',
  //   limitations:
  //     'Limited to Excel and SQL data. Queries are restricted to available structured data.',
  //   priceId:
  //     process.env.NODE_ENV == 'production'
  //       ? 'price_1Qx50HGMELJF59fV9kk6ePT2'
  //       : 'price_1QriQnGMELJF59fVTzw8KpXA',
  // },
  {
    name: 'HR Analyst',
    icon: <Users />,
    link: '/hr',
    usage: {
      trialDays: 3,
      trialLimit: '10 chat messages',
      purchaseBlock: '10 chat messages',
      price: 19.99,
    },
    description:
      'Query a database of Kazakhstan IT developers using natural language and get AI-powered insights with text-to-SQL analysis.',
    features: [
      'Advanced text-to-SQL query processing',
      'Execution planner with step-by-step breakdown',
      'Data visualization for key insights',
      'Export query results and visualized reports',
    ],
    targetAudience:
      'HR professionals, recruiters, and companies seeking data-driven insights into the Kazakhstan IT talent market.',
    limitations:
      'Limited to Kazakhstan IT developer database. Queries are restricted to available structured data.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qmt5yGMELJF59fVFCO14zbc'
        : 'price_1QmYJoGMELJF59fV1JcSdroL',
  },
  {
    name: 'Kaspi Analyst',
    icon: <Users />,
    link: '/kaspi-analyst',
    usage: {
      trialDays: 3,
      trialLimit: '10 chat messages',
      purchaseBlock: '10 chat messages',
      price: 9.99,
    },
    description: 'Talk to your Kaspi Data.',
    features: [
      'Advanced text-to-SQL query processing',
      'Execution planner with step-by-step breakdown',
      'Data visualization for key insights',
      'Export query results and visualized reports',
    ],
    targetAudience:
      'Kaspi users, accountants, and companies seeking data-driven insights into the Kazakhstan IT talent market.',
    limitations:
      'Limited to Kaspi Data. Queries are restricted to available structured data.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1QquZmGMELJF59fVOXnEFnbN'
        : 'price_1QqucdGMELJF59fVcQpSq47w',
  },
  {
    name: 'Table Generator',
    icon: <Table />,
    link: '/table',
    usage: {
      trialDays: 3,
      trialLimit: '1000 files',
      purchaseBlock: '1000 files',
      price: 19.99,
    },
    description:
      'Automatically organize your data files into structured tables and query them conversationally.',
    features: [
      'Automatic table generation from multiple file sources',
      'Custom column organization',
      'Natural language querying capabilities',
      'Export to Excel or Google Spreadsheets',
    ],
    targetAudience:
      'Business analysts, managers, and professionals working with large datasets.',
    limitations: 'Processing time may vary based on file size and complexity.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qu8EQGMELJF59fVVl3ZBuSD'
        : 'price_1QrsLnGMELJF59fVTzw8KpXB',
  },
  {
    name: 'Q&A Research Assistant',
    icon: <FileText />,
    link: '/q&a',
    usage: {
      trialDays: 3,
      trialLimit: '100 quick searches',
      purchaseBlock: '200 quick searches and 2 deep searches',
      price: 19.99,
    },
    description:
      'Analyze and extract insights from large document collections of 10,000+ files.',
    features: [
      'Large-scale document analysis',
      'Personalized insights generation',
      'Advanced search and categorization',
      'Due diligence support',
    ],
    targetAudience:
      'Venture investors, recruiters, sales teams, developers, and legal professionals.',
    limitations: 'Processing time scales with document collection size.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1QNUy9GMELJF59fVHDFbnJJq'
        : 'price_1QrsLpGMELJF59fVTzw8KpXC',
  },
  {
    name: 'YouTube Golden Nuggets',
    icon: <Youtube />,
    link: '/youtube',
    usage: {
      trialDays: 3,
      trialLimit: '10 videos',
      purchaseBlock: '10 videos',
      price: 19.99,
    },
    description:
      'Extracts insightful quotes from your favorite YouTube podcasts and lectures.',
    features: [
      'Transcript generation and cleanup',
      'Identification of unique and thought-provoking quotes',
      'Insightful highlights per hour of content',
    ],
    targetAudience: 'Podcast enthusiasts, students, and researchers.',
    limitations:
      'Longer videos may take more time to process; optimization for speed is in progress.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qh944GMELJF59fVGS7BA7qn'
        : 'price_1QgkVqGMELJF59fVl2HbbAkx',
  },
  {
    name: 'Lecture Notes Generator',
    icon: <BookOpen />,
    link: '/lecture',
    usage: {
      trialDays: 3,
      trialLimit: '10 videos',
      purchaseBlock: '10 videos',
      price: 19.99,
    },
    description:
      'Upload video lectures and get editable, exportable lecture notes.',
    features: [
      'Automatic transcription and summarization of video lectures',
      'Editable notes with formatting options',
      'Export lecture notes as PDF',
    ],
    targetAudience: 'Students from schools, universities, and online courses.',
    limitations:
      'Processing may take some time; you will receive an email once ready.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1QmCYCGMELJF59fVx8BGjrpP'
        : 'price_1QjeDOGMELJF59fVJ10mhSjl',
  },
  {
    name: 'AI Librarian',
    icon: <Files />,
    link: '/librarian',
    usage: {
      trialDays: 3,
      trialLimit: '100 pages for input files and 100 pages for questions',
      purchaseBlock: '100 pages',
      price: 19.99,
    },
    description:
      'Upload company knowledge base and get AI-powered answers to your questions.',
    features: [
      'Deep analysis of knowledge base documents',
      'Intelligent question answering based on your content',
      'Export analysis results and answers',
    ],
    targetAudience:
      'Companies looking to analyze their documentation and get quick, accurate answers.',
    limitations:
      'Only PDF files are supported for both knowledge base and questions documents.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1QkQ2UGMELJF59fVan9VDIrb'
        : 'price_1QkOlOGMELJF59fVc1WWGmDb',
  },
  {
    name: 'Recruiter (Screening)',
    icon: <FileText />,
    link: '/recruiter',
    usage: {
      trialDays: 3,
      trialLimit: '1000 job candidates for your vacancy/position',
      purchaseBlock: '1000 job candidates',
      price: 19.99,
    },
    description:
      'Upload job candidates’ resumes, describe your vacancy, ideal candidate, and get AI-powered evaluation of candidates.',
    features: [
      'Resume parsing and analysis',
      'Immediate evaluation of candidates',
      'No comparison bias in evaluation',
    ],
    targetAudience:
      'HR professionals, recruiters, and companies looking to automate candidate evaluation.',
    limitations:
      'Only LinkedIn profiles are supported for URL input. Resume parsing may not work for all formats.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1QpmKfGMELJF59fVIHSTh2zG'
        : 'price_1QpmMaGMELJF59fVFjwEamKG',
  },
  {
    name: 'AI Sales Assistant',
    icon: <FileText />,
    link: '/calls',
    usage: {
      trialDays: 30,
      trialLimit: '10 free calls',
      purchaseBlock: '100 calls per 4,99 $',
      price: 4.99,
    },
    description: 'Upload your managers calls and get feedback from AI agent.',
    features: [
      'Scoring system for your managers',
      'Clients demand identity',
      'No comparison bias in evaluation',
    ],
    targetAudience: 'Salesmen, Head of Sales, C-levels',
    limitations: 'Only videos and audios',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1QqrwXGMELJF59fVfeTvlXKN'
        : 'price_1QqrvJGMELJF59fVzq4JTAc9',
  },
  {
    name: 'Pitch Deck Analyzer',
    icon: <FileText />,
    link: '/pitch',
    usage: {
      trialDays: 3,
      trialLimit: 'Unlimited pitch decks',
      purchaseBlock: 'Monthly',
      price: 19.99,
    },
    description:
      'Analyzes startup pitch decks and generates investment memos within 5 minutes.',
    features: [
      'Recommendation based on decision tree analysis',
      'Pre-mortem and pre-parade assessments',
      'Team, market, and timing analysis',
      'Traction evaluation and TAM/SAM/SOM analysis',
      'Presentation quality score (Y Combinator criteria)',
    ],
    targetAudience:
      'Investors and VCs analyzing startups at early stages (pre-seed to Series A).',
    limitations:
      'Best suited for early-stage startups; may not handle late-stage companies effectively.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qh956GMELJF59fVn0jKPyee'
        : 'price_1QgeMrGMELJF59fVFu5eoFRG',
  },
  {
    name: 'Top VC Funds',
    icon: <Table />,
    link: '/vc',
    usage: {
      trialDays: 3,
      trialLimit: 'Unlimited queries',
      purchaseBlock: 'Monthly',
      price: 19.99,
    },
    description:
      'Interact with a database of 3000+ startups from top VC portfolios.',
    features: [
      'Search by funding year, industry, or funding amount',
      'Generates filters and queries in real time',
      'Text-to-SQL capabilities',
    ],
    targetAudience: 'Researchers, investors, and data analysts.',
    limitations:
      'Does not support complex queries requiring multi-level filters yet.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qh93dGMELJF59fVQejstIAp'
        : 'price_1QghoxGMELJF59fVmaVgA1Ot',
  },
  {
    name: 'IOI / ICPC Programmers',
    icon: <Users />,
    link: '/icpcioi',
    usage: {
      trialDays: 3,
      trialLimit: 'Unlimited profiles',
      purchaseBlock: 'Monthly',
      price: 19.99,
    },
    description:
      'Analyzes LinkedIn profiles of ICPC and IOI finalists for career insights.',
    features: [
      'Country-to-country migration patterns',
      'Top companies employing finalists',
      'Skills and programming languages analysis',
    ],
    targetAudience: 'Tech recruiters and competitive programming enthusiasts.',
    limitations: 'Limited by the availability of LinkedIn profiles.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qh938GMELJF59fVkJIcHRPk'
        : 'price_1QghpDGMELJF59fVvMakA1m1',
  },
  {
    name: 'S&P500 companies 2024 Results',
    icon: <BarChart2 />,
    link: '/s&p500',
    usage: {
      trialDays: 3,
      trialLimit: 'Unlimited queries',
      purchaseBlock: 'Monthly',
      price: 19.99,
    },
    description:
      'Performs financial analysis on S&P 500 companies based on 2024 all quarters data.',
    features: [
      'N^2 comparison queries for companies',
      'Generates histograms and pivot tables',
      'Provides insights on profitability and growth',
    ],
    targetAudience: 'Financial analysts and decision-makers.',
    limitations: 'Not optimized for extremely large datasets.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qh92GGMELJF59fVQLr26lPv'
        : 'price_1QghpbGMELJF59fVO14XduLA',
  },
  {
    name: 'YC Companies Database',
    icon: <Table />,
    link: '/yc',
    usage: {
      trialDays: 3,
      trialLimit: 'Unlimited queries',
      purchaseBlock: 'Monthly',
      price: 19.99,
    },
    description: 'Analyzes 5023 YC graduate companies for trends and insights.',
    features: [
      'Breakdown by country, city, and founder demographics',
      'University and company history analysis',
      'Fast query responses for large datasets',
    ],
    targetAudience: 'Entrepreneurs and startup enthusiasts.',
    limitations: 'May take up to 30 seconds for large queries.',
    priceId:
      process.env.NODE_ENV == 'production'
        ? 'price_1Qh91hGMELJF59fVcmll6A6e'
        : 'price_1QghpuGMELJF59fVwpknbezX',
  },
  // {
  //   name: 'ACQ Fan Quiz',
  //   icon: <MessageCircle />,
  //   link: '/acq',
  //   usage: {
  //     trialDays: 3,
  //     trialLimit: 'Unlimited quizzes',
  //     purchaseBlock: 'Monthly',
  //     price: 19.99,
  //   },
  //   description: 'Quiz yourself on stories from the Acquired podcast.',
  //   features: [
  //     'Thousands of questions from podcast episodes',
  //     'Covers IPOs, acquisitions, and founder stories',
  //     'Global leaderboard for competition',
  //   ],
  //   targetAudience: 'Acquired podcast fans.',
  //   limitations: 'Limited to episodes released before December 2024.',
  //   priceId:
  //     process.env.NODE_ENV == 'production'
  //       ? 'price_1Qh91HGMELJF59fV5JFdXKB0'
  //       : 'price_1QghqBGMELJF59fVEaigdVXs',
  // },
];

export default popularAgents;
