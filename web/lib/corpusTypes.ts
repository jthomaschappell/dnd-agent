export type CorpusListFile = { name: string; path: string };

export type CorpusListResponse = {
  dirs: string[];
  files: CorpusListFile[];
};

export type CorpusFileResponse = {
  path: string;
  content: string;
};
