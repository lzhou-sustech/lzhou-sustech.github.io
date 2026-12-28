/* Contributions checked against the linked primary papers. */
window.LZ_RESEARCH_GALLERY = [
  {
    "id": "coding",
    "title": "Shannon Theory",
    "headline": "Coding at finite blocklengths",
    "question": "How does the available blocklength affect compression and communication rates?",
    "image": "source-coding.webp",
    "area": [
      1,
      3,
      48,
      31
    ],
    "alt": "Correlated glass terrain sources enter an encoder; common and private streams feed two reconstructions, with coarse-to-fine layers in the foreground.",
    "papers": [
      {
        "title": "Discrete Lossy Gray-Wyner Revisited: Second-Order Asymptotics, Large and Moderate Deviations",
        "year": 2017,
        "url": "https://arxiv.org/abs/1512.01090"
      },
      {
        "title": "Second-Order and Moderate Deviation Asymptotics for Successive Refinement",
        "year": 2017,
        "url": "https://arxiv.org/abs/1601.04500"
      },
      {
        "title": "Non-Asymptotic Converse Bounds and Refined Asymptotics for Two Lossy Source Coding Problems",
        "year": 2019,
        "url": "https://arxiv.org/abs/1708.05496"
      },
      {
        "title": "Achievable Refined Asymptotics for Successive Refinement Using Gaussian Codebooks",
        "year": 2023,
        "url": "https://arxiv.org/abs/2208.03926"
      },
      {
        "title": "Achievable Second-Order Asymptotics for MAC and RAC with Additive Non-Gaussian Noise",
        "year": 2025,
        "url": "https://arxiv.org/abs/2410.10312"
      },
      {
        "title": "The Dispersion of Broadcast Channels With Degraded Message Sets Using Spherical Codebooks",
        "year": 2026,
        "url": "https://arxiv.org/abs/2410.17540"
      },
      {
        "title": "Successive Refinement of Shannon Cipher System Under Maximal Leakage",
        "year": 2025,
        "url": "https://arxiv.org/abs/2308.07203"
      }
    ],
    "contributions": [
      {
        "title": "Shared and private descriptions",
        "caption": "Characterized the second-order region, reliability, and moderate deviations for discrete lossy Gray–Wyner coding under mild source conditions.",
        "focus": [
          58,
          32
        ],
        "paper": 0
      },
      {
        "title": "Coarse-to-fine reconstruction",
        "caption": "Derived second-order and moderate-deviation limits for successive refinement with joint distortion control.",
        "focus": [
          29,
          77
        ],
        "paper": 1
      },
      {
        "title": "Finite-blocklength converses",
        "caption": "Developed non-asymptotic converse bounds and refined asymptotics for the Kaspi and Fu–Yeung problems. Gaussian-codebook work gives achievable refinements for arbitrary memoryless sources.",
        "focus": [
          43,
          31
        ],
        "paper": 2
      },
      {
        "title": "Multiuser finite-blocklength theory",
        "caption": "Second-order achievable rate regions quantify how decoding and non-Gaussian noise affect multiple-access, random-access, and broadcast channels.",
        "focus": [
          41,
          27
        ],
        "paper": 4,
        "image": "wireless-networks.webp",
        "alt": "Short packet links connect a multiuser base, UAVs and satellite; a pilot beam diagnoses a coral defective reflecting-surface element beside sea and underwater nodes."
      },
      {
        "title": "Leakage-aware compression",
        "caption": "The asymptotically optimal normalized maximal-leakage region is characterized for successive refinement under partial-secrecy conditions.",
        "focus": [
          61,
          70
        ],
        "paper": 6,
        "image": "security-privacy.webp",
        "alt": "Two transmitters communicate within ambient noise to a receiver holding two separate secret keys; a warden observes and coarse/fine reconstructions sit under a glass shield."
      }
    ]
  },
  {
    "id": "inference",
    "title": "Statistical Inference and Learning",
    "headline": "From testing to noisy search",
    "question": "How much evidence do we need to match sequences, detect outliers or locate a moving target?",
    "image": "statistical-inference.webp",
    "area": [
      0.5,
      38,
      38,
      27
    ],
    "alt": "An optical lens highlights a coral outlier among observation streams; paired sample sequences are linked and arriving samples pass a sequential stopping gate.",
    "papers": [
      {
        "title": "Second-Order Asymptotically Optimal Statistical Classification",
        "year": 2020,
        "url": "https://arxiv.org/abs/1806.00739"
      },
      {
        "title": "Second-Order Asymptotically Optimal Outlier Hypothesis Testing",
        "year": 2022,
        "url": "https://arxiv.org/abs/2009.03505"
      },
      {
        "title": "Large and Small Deviations for Statistical Sequence Matching",
        "year": 2024,
        "url": "https://arxiv.org/abs/2407.02816"
      },
      {
        "title": "Sequential Outlier Hypothesis Testing under Universality Constraints",
        "year": 2025,
        "url": "https://arxiv.org/abs/2404.14221"
      },
      {
        "title": "Exponentially Consistent Outlier Hypothesis Testing for Continuous Sequences",
        "year": 2025,
        "url": "https://arxiv.org/abs/2405.01161"
      },
      {
        "title": "Resolution Limits for the Noisy Non-Adaptive 20 Questions Problem",
        "year": 2021,
        "url": "https://arxiv.org/abs/2004.07231"
      },
      {
        "title": "Resolution Limits of Non-Adaptive 20 Questions Search for Multiple Targets",
        "year": 2022,
        "url": "https://arxiv.org/abs/2101.06843"
      },
      {
        "title": "Resolution Limits of Non-Adaptive 20 Questions Search for a Moving Target",
        "year": 2023,
        "url": "https://arxiv.org/abs/2206.08884"
      },
      {
        "title": "Resolution Limits of Non-Adaptive 20 Questions Estimation for Tracking Multiple Moving Targets",
        "year": 2026,
        "url": "https://arxiv.org/abs/2507.02274"
      },
      {
        "title": "Achievable Resolution Limits for the Noisy Adaptive 20 Questions Problem",
        "year": 2021,
        "url": "https://arxiv.org/abs/2105.00265"
      },
      {
        "title": "Privacy-Utility Tradeoff for Hypothesis Testing Over A Noisy Channel",
        "year": 2021,
        "url": "https://arxiv.org/abs/2006.02869"
      }
    ],
    "contributions": [
      {
        "title": "Classification and outlier detection",
        "caption": "Derived second-order error tradeoffs for classification and outlier testing with unknown generating distributions, including rejection decisions.",
        "focus": [
          25,
          45
        ],
        "paper": 1
      },
      {
        "title": "Who matches whom?",
        "caption": "Established sequence-matching guarantees in large and small deviations, with optimality for known match counts.",
        "focus": [
          62,
          47
        ],
        "paper": 2
      },
      {
        "title": "Decide as evidence arrives",
        "caption": "Developed outlier tests under universal sample-size constraints, with tight exponent bounds for one outlier. Continuous-observation tests give exponential error guarantees under their stated conditions.",
        "focus": [
          88,
          54
        ],
        "paper": 3
      },
      {
        "title": "Finite-query resolution limits",
        "caption": "Non-asymptotic bounds and second-order approximations for non-adaptive search with query-dependent noise.",
        "focus": [
          26,
          16
        ],
        "paper": 5,
        "image": "noisy-search.webp",
        "alt": "Parallel glass query maps and an adaptive branching sequence narrow uncertainty around moving boat and rover targets."
      },
      {
        "title": "Adaptive querying and stopping",
        "caption": "Achievable adaptive search procedures use variable-length feedback ideas and a termination strategy to improve resolution.",
        "focus": [
          77,
          18
        ],
        "paper": 9,
        "image": "noisy-search.webp",
        "alt": "Parallel glass query maps and an adaptive branching sequence narrow uncertainty around moving boat and rover targets."
      },
      {
        "title": "Multiple and moving targets",
        "caption": "Resolution bounds extend to multiple targets and unknown motion; a single information-density threshold simplifies multi-target tracking.",
        "focus": [
          65,
          56
        ],
        "paper": 8,
        "image": "noisy-search.webp",
        "alt": "Parallel glass query maps and an adaptive branching sequence narrow uncertainty around moving boat and rover targets."
      }
    ]
  },
  {
    "id": "rdp",
    "headline": "Reconstructing correlated sources",
    "question": "How much can two decoders share when each reconstruction must also match its source distribution?",
    "image": "topics.webp",
    "alt": "Three views of a mountain lake illustrate the difference between coarse and detailed reconstruction.",
    "area": [
      54,
      2,
      44,
      36
    ],
    "papers": [
      {
        "title": "Rate-Distortion-Perception Tradeoff for the Gray-Wyner Problem",
        "year": 2026,
        "url": "https://arxiv.org/abs/2601.11257"
      }
    ],
    "contributions": [
      {
        "title": "Common and private messages",
        "caption": "The encoder observes two correlated sources. Each decoder receives one common message and its own private message to reconstruct its source.",
        "paper": 0,
        "focus": [
          23,
          44
        ]
      },
      {
        "title": "Two measures of fidelity",
        "caption": "Distortion compares a reconstruction with its original. Perception measures how closely the distribution of reconstructed sequences matches the source distribution.",
        "paper": 0,
        "focus": [
          50,
          44
        ]
      },
      {
        "title": "Optimal rate region",
        "caption": "We characterize the first-order rate region. A mutual information term determines the common rate, and two conditional rate–distortion–perception functions determine the private rates.",
        "paper": 0,
        "focus": [
          79,
          44
        ]
      }
    ],
    "title": "Rate–Distortion–Perception Theory"
  },
  {
    "id": "security",
    "title": "Covert Communication",
    "headline": "Communication under observation",
    "question": "How can users send messages or generate keys while making transmission difficult to detect?",
    "image": "security-privacy.webp",
    "area": [
      31,
      67,
      39,
      29
    ],
    "alt": "Two transmitters communicate within ambient noise to a receiver holding two separate secret keys; a warden observes and coarse/fine reconstructions sit under a glass shield.",
    "papers": [
      {
        "title": "Capacity Region for Covert Secret Key Generation Over Multiple Access Channels",
        "year": 2026,
        "url": "https://arxiv.org/abs/2504.05828"
      },
      {
        "title": "Collaborative Secret and Covert Communications for Multi-User Multi-Antenna Uplink UAV Systems: Design and Optimization",
        "year": 2025,
        "url": "https://arxiv.org/abs/2407.05738"
      },
      {
        "title": "Channel Inversion Power Control-Aided Multi-User Secret and Covert UAV Communications",
        "year": 2026,
        "url": "https://ieeexplore.ieee.org/document/11355736/"
      }
    ],
    "contributions": [
      {
        "title": "Covert key generation",
        "caption": "Bounds on the key-rate region for two users sharing separate secret keys with one receiver while hiding the key-generation process.",
        "focus": [
          73,
          35
        ],
        "paper": 0
      },
      {
        "title": "Collaborative transmission",
        "caption": "In a multiuser UAV uplink, users coordinate their transmissions to support both secret and covert communication.",
        "paper": 1,
        "focus": [
          32,
          44
        ]
      },
      {
        "title": "Power control",
        "caption": "Channel inversion adjusts transmit power in response to channel conditions. We study how it affects secret and covert UAV links.",
        "paper": 2,
        "focus": [
          68,
          40
        ]
      }
    ]
  },
  {
    "id": "wireless",
    "title": "Wireless Communications",
    "headline": "Wireless links and low-altitude networks",
    "question": "How can wireless systems diagnose faults, schedule users and connect aircraft?",
    "image": "wireless-networks.webp",
    "area": [
      71,
      40,
      28,
      53
    ],
    "alt": "Short packet links connect a multiuser base, UAVs and satellite; a pilot beam diagnoses a coral defective reflecting-surface element beside sea and underwater nodes.",
    "papers": [
      {
        "title": "Over-the-Air Diagnosis of Defective Elements in Intelligent Reflecting Surface",
        "year": 2026,
        "url": "https://arxiv.org/abs/2408.00379"
      },
      {
        "title": "Efficient User Scheduling for Uplink Hybrid Satellite-Terrestrial Communication",
        "year": 2023,
        "url": "https://arxiv.org/abs/2210.12920"
      },
      {
        "title": "Low-Altitude Wireless Networks: A Comprehensive Survey",
        "year": 2026,
        "url": "https://arxiv.org/abs/2509.11607"
      }
    ],
    "contributions": [
      {
        "title": "Over-the-air fault diagnosis",
        "caption": "Noisy twenty-questions methods identify defective intelligent-reflecting-surface elements from reflected pilot measurements.",
        "focus": [
          18,
          49
        ],
        "paper": 0
      },
      {
        "title": "Satellite and terrestrial links",
        "caption": "We study how to schedule uplink users efficiently in a network that combines satellite and terrestrial links.",
        "paper": 1,
        "focus": [
          63,
          21
        ]
      },
      {
        "title": "Low-altitude networks",
        "caption": "Our survey examines the communication requirements and network architectures that support low-altitude flight.",
        "paper": 2,
        "focus": [
          46,
          34
        ]
      }
    ]
  }
];
