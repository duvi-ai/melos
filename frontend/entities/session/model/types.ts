import type { Role } from './role';

export type MyOrganization = {
  id: string;
  name: string;
  time_zone: string;
  role: Role;
  job_title: string;
};

export type Me = {
  id: string;
  email: string;
  name: string;
  time_zone: string;
  organizations: MyOrganization[];
};

export type SessionUser = {
  id: string;
  email: string;
  name: string;
  time_zone: string;
};

export type SessionData = {
  token: string;
  expires_at: string;
  user: SessionUser;
};

export type Organization = {
  id: string;
  name: string;
  time_zone: string;
  writing_rules: string;
  private_words: string[];
  role: Role;
  created_at: string;
};
