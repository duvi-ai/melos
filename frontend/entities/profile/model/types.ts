export type Profile = {
  job_title: string;
  about: string;
  banned_words: string[];
  writes_posts: boolean;
};

export type VoiceSample = {
  id: string;
  text: string;
  created_at: string;
};
