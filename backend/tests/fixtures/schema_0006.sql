-- Source: prior delivery baseline schema, schema only, no data.

CREATE TABLE achievements (
	id INTEGER NOT NULL,
	code VARCHAR(40) NOT NULL,
	title VARCHAR(120) NOT NULL,
	description VARCHAR(255) NOT NULL,
	icon VARCHAR(32) NOT NULL,
	bonus_reward INTEGER NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE UNIQUE INDEX ix_achievements_code ON achievements (code);

CREATE TABLE audit_events (
	id INTEGER NOT NULL,
	actor_id INTEGER,
	object_type VARCHAR(40) NOT NULL,
	object_id VARCHAR(64) NOT NULL,
	old_status VARCHAR(64),
	new_status VARCHAR(64),
	reason TEXT,
	meta JSON,
	timestamp DATETIME NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE INDEX ix_audit_events_actor_id ON audit_events (actor_id);
CREATE INDEX ix_audit_events_object_id ON audit_events (object_id);
CREATE INDEX ix_audit_events_object_type ON audit_events (object_type);

CREATE TABLE beta_daily_spend (
	day DATE NOT NULL,
	user_id INTEGER NOT NULL,
	cohort VARCHAR(12) NOT NULL,
	reserved_kopeks INTEGER NOT NULL,
	calls INTEGER NOT NULL,
	PRIMARY KEY (day, user_id, cohort)
)

;

CREATE TABLE content_items (
	id INTEGER NOT NULL,
	kind VARCHAR(32) NOT NULL,
	family_id VARCHAR(80),
	topic_id VARCHAR(40),
	skill_id VARCHAR(64),
	origin VARCHAR(32) NOT NULL,
	responsible_id INTEGER,
	ref_key VARCHAR(120) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE INDEX ix_content_items_family_id ON content_items (family_id);
CREATE INDEX ix_content_items_kind ON content_items (kind);
CREATE UNIQUE INDEX ix_content_items_ref_key ON content_items (ref_key);
CREATE INDEX ix_content_items_topic_id ON content_items (topic_id);

CREATE TABLE external_npd_incomes (
	id INTEGER NOT NULL,
	year INTEGER NOT NULL,
	month INTEGER NOT NULL,
	amount_rub INTEGER NOT NULL,
	description VARCHAR(255) NOT NULL,
	payment_env VARCHAR(16) NOT NULL,
	created_by INTEGER,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE INDEX ix_external_npd_incomes_year ON external_npd_incomes (year);

CREATE TABLE leads (
	id INTEGER NOT NULL,
	ticket_number VARCHAR(32) NOT NULL,
	kind VARCHAR(30) NOT NULL,
	name VARCHAR(120),
	email VARCHAR(255) NOT NULL,
	contact VARCHAR(120),
	topic VARCHAR(120),
	message TEXT,
	meta JSON,
	status VARCHAR(20) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE INDEX ix_leads_kind ON leads (kind);
CREATE UNIQUE INDEX ix_leads_ticket_number ON leads (ticket_number);

CREATE TABLE login_flows (
	browser VARCHAR(64) NOT NULL,
	provider VARCHAR(12) NOT NULL,
	state_hash VARCHAR(64) NOT NULL,
	verifier VARCHAR(100) NOT NULL,
	expires DATETIME NOT NULL,
	identity VARCHAR(64),
	PRIMARY KEY (browser)
)

;
CREATE INDEX ix_login_flows_expires ON login_flows (expires);

CREATE TABLE platform_settings (
	"key" VARCHAR(64) NOT NULL,
	value JSON NOT NULL,
	updated_at DATETIME NOT NULL,
	PRIMARY KEY ("key")
)

;

CREATE TABLE rate_limit_events (
	id INTEGER NOT NULL,
	bucket VARCHAR(120) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE INDEX ix_rate_limit_bucket_created ON rate_limit_events (bucket, created_at);

CREATE TABLE rights_bases (
	id INTEGER NOT NULL,
	type VARCHAR(32) NOT NULL,
	holder VARCHAR(160) NOT NULL,
	agreement_ref VARCHAR(160),
	owner_declaration_ref VARCHAR(160),
	creation_date VARCHAR(32),
	source_commit VARCHAR(64),
	evidence_ref VARCHAR(255),
	human_contribution TEXT,
	third_party_components JSON NOT NULL,
	review_date VARCHAR(32),
	reviewer_id VARCHAR(120),
	evidence_hash VARCHAR(64),
	attribution TEXT,
	territory VARCHAR(32) NOT NULL,
	term_type VARCHAR(24) NOT NULL,
	valid_from DATETIME,
	valid_until DATETIME,
	status VARCHAR(24) NOT NULL,
	approved_version_ids JSON NOT NULL,
	scope_meta JSON,
	reviewed_by INTEGER,
	reviewed_at DATETIME,
	reason TEXT,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id)
)

;

CREATE TABLE topics (
	id VARCHAR(40) NOT NULL,
	subject VARCHAR(10) NOT NULL,
	exam_type VARCHAR(10) NOT NULL,
	title VARCHAR(200) NOT NULL,
	description TEXT NOT NULL,
	kim_number VARCHAR(20) NOT NULL,
	mascot VARCHAR(20) NOT NULL,
	order_index INTEGER NOT NULL,
	is_free_trial BOOLEAN NOT NULL,
	estimated_minutes INTEGER NOT NULL,
	PRIMARY KEY (id)
)

;
CREATE INDEX ix_topics_exam_type ON topics (exam_type);
CREATE INDEX ix_topics_subject ON topics (subject);

CREATE TABLE users (
	id INTEGER NOT NULL,
	name VARCHAR(120) NOT NULL,
	email VARCHAR(255) NOT NULL,
	password_hash VARCHAR(255) NOT NULL,
	role VARCHAR(20) NOT NULL,
	is_active BOOLEAN NOT NULL,
	session_version INTEGER NOT NULL,
	is_owner BOOLEAN NOT NULL,
	beta_cohort VARCHAR(12),
	beta_access_until DATETIME,
	beta_guardian_email VARCHAR(255),
	grade INTEGER,
	exam_type VARCHAR(10) NOT NULL,
	subjects JSON NOT NULL,
	target_score INTEGER,
	exam_date DATE,
	consent_pdn BOOLEAN NOT NULL,
	consent_parent BOOLEAN NOT NULL,
	age_category VARCHAR(20) NOT NULL,
	offer_accepted BOOLEAN NOT NULL,
	offer_version VARCHAR(40),
	consent_marketing BOOLEAN NOT NULL,
	consent_recorded_at DATETIME,
	email_verified BOOLEAN NOT NULL,
	parent_confirmed_at DATETIME,
	parent_consent_status VARCHAR(24) NOT NULL,
	parent_consent_version VARCHAR(40),
	parent_stats_enabled BOOLEAN NOT NULL,
	docs_accepted_version VARCHAR(40),
	referral_code VARCHAR(32) NOT NULL,
	referred_by_id INTEGER,
	referral_bonus_paid BOOLEAN NOT NULL,
	invite_code VARCHAR(32) NOT NULL,
	bonus_points INTEGER NOT NULL,
	streak_days INTEGER NOT NULL,
	last_active_date DATE,
	diag JSON,
	route_prefs JSON,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(referred_by_id) REFERENCES users (id) ON DELETE SET NULL
)

;
CREATE INDEX ix_users_beta_cohort ON users (beta_cohort);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_id ON users (id);
CREATE UNIQUE INDEX ix_users_invite_code ON users (invite_code);
CREATE UNIQUE INDEX ix_users_referral_code ON users (referral_code);

CREATE TABLE analytics_events (
	id INTEGER NOT NULL,
	user_id INTEGER,
	event VARCHAR(80) NOT NULL,
	path VARCHAR(255),
	meta JSON,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
)

;
CREATE INDEX ix_analytics_events_event ON analytics_events (event);

CREATE TABLE assessment_sessions (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	scope VARCHAR(32) NOT NULL,
	topic_id VARCHAR(40),
	skill_matrix_version VARCHAR(32) NOT NULL,
	issued_task_ids JSON NOT NULL,
	issued_version_ids JSON NOT NULL,
	issued_snapshots JSON NOT NULL,
	expected_count INTEGER NOT NULL,
	is_graded BOOLEAN NOT NULL,
	scoring_revision VARCHAR(24) NOT NULL,
	state VARCHAR(24) NOT NULL,
	result_payload JSON,
	created_at DATETIME NOT NULL,
	finished_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_assessment_sessions_topic_id ON assessment_sessions (topic_id);
CREATE INDEX ix_assessment_sessions_user_id ON assessment_sessions (user_id);

CREATE TABLE beta_family_requests (
	id INTEGER NOT NULL,
	parent_id INTEGER NOT NULL,
	child_id INTEGER NOT NULL,
	status VARCHAR(16) NOT NULL,
	created_at DATETIME NOT NULL,
	decided_at DATETIME,
	PRIMARY KEY (id),
	CONSTRAINT uq_beta_family_pair UNIQUE (parent_id, child_id),
	FOREIGN KEY(parent_id) REFERENCES users (id),
	FOREIGN KEY(child_id) REFERENCES users (id)
)

;
CREATE INDEX ix_beta_family_requests_child_id ON beta_family_requests (child_id);
CREATE INDEX ix_beta_family_requests_parent_id ON beta_family_requests (parent_id);

CREATE TABLE beta_invitations (
	id INTEGER NOT NULL,
	token_hash VARCHAR(64) NOT NULL,
	email VARCHAR(255) NOT NULL,
	role VARCHAR(20) NOT NULL,
	age_category VARCHAR(20) NOT NULL,
	cohort VARCHAR(12) NOT NULL,
	guardian_email VARCHAR(255),
	consent_ref VARCHAR(120),
	consent_version VARCHAR(40) NOT NULL,
	created_by INTEGER NOT NULL,
	created_at DATETIME NOT NULL,
	expires_at DATETIME NOT NULL,
	access_until DATETIME NOT NULL,
	used_by INTEGER,
	revoked_at DATETIME,
	PRIMARY KEY (id),
	UNIQUE (token_hash),
	FOREIGN KEY(created_by) REFERENCES users (id),
	FOREIGN KEY(used_by) REFERENCES users (id)
)

;
CREATE INDEX ix_beta_invitations_email ON beta_invitations (email);

CREATE TABLE beta_password_resets (
	id INTEGER NOT NULL,
	token_hash VARCHAR(64) NOT NULL,
	user_id INTEGER NOT NULL,
	created_by INTEGER NOT NULL,
	cohort VARCHAR(12) NOT NULL,
	session_version INTEGER NOT NULL,
	created_at DATETIME NOT NULL,
	expires_at DATETIME NOT NULL,
	used_at DATETIME,
	revoked_at DATETIME,
	PRIMARY KEY (id),
	UNIQUE (token_hash),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(created_by) REFERENCES users (id)
)

;
CREATE INDEX ix_beta_password_resets_user_id ON beta_password_resets (user_id);

CREATE TABLE bonus_ledger (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	amount INTEGER NOT NULL,
	reason VARCHAR(80) NOT NULL,
	description VARCHAR(255) NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_bonus_ledger_user_id ON bonus_ledger (user_id);

CREATE TABLE bookmarks (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	kind VARCHAR(20) NOT NULL,
	ref_id VARCHAR(64) NOT NULL,
	topic_id VARCHAR(40),
	title VARCHAR(200) NOT NULL,
	note TEXT NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_user_bookmark UNIQUE (user_id, kind, ref_id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_bookmarks_user_id ON bookmarks (user_id);

CREATE TABLE content_issue_reports (
	id INTEGER NOT NULL,
	ticket_number VARCHAR(32) NOT NULL,
	user_id INTEGER,
	task_id INTEGER,
	lecture_segment_id VARCHAR(64),
	content_version_id INTEGER,
	reason VARCHAR(64) NOT NULL,
	comment TEXT,
	status VARCHAR(24) NOT NULL,
	created_at DATETIME NOT NULL,
	updated_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
)

;
CREATE INDEX ix_content_issue_reports_lecture_segment_id ON content_issue_reports (lecture_segment_id);
CREATE INDEX ix_content_issue_reports_task_id ON content_issue_reports (task_id);
CREATE UNIQUE INDEX ix_content_issue_reports_ticket_number ON content_issue_reports (ticket_number);
CREATE INDEX ix_content_issue_reports_user_id ON content_issue_reports (user_id);

CREATE TABLE content_versions (
	id INTEGER NOT NULL,
	item_id INTEGER NOT NULL,
	revision INTEGER NOT NULL,
	payload JSON NOT NULL,
	raw_hash VARCHAR(64) NOT NULL,
	norm_hash VARCHAR(64) NOT NULL,
	generator_version VARCHAR(32),
	seed INTEGER,
	parameters JSON,
	answer_spec JSON,
	declared_dependencies JSON NOT NULL,
	withdrawn BOOLEAN NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(item_id) REFERENCES content_items (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_content_versions_item_id ON content_versions (item_id);
CREATE INDEX ix_content_versions_norm_hash ON content_versions (norm_hash);
CREATE INDEX ix_content_versions_raw_hash ON content_versions (raw_hash);

CREATE TABLE lecture_completions (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	topic_id VARCHAR(40) NOT NULL,
	completed_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_lecture_user_topic UNIQUE (user_id, topic_id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_lecture_completions_topic_id ON lecture_completions (topic_id);
CREATE INDEX ix_lecture_completions_user_id ON lecture_completions (user_id);

CREATE TABLE mock_exams (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	subject VARCHAR(10) NOT NULL,
	exam_type VARCHAR(10) NOT NULL,
	status VARCHAR(20) NOT NULL,
	task_ids JSON NOT NULL,
	time_limit_sec INTEGER NOT NULL,
	correct_count INTEGER NOT NULL,
	total INTEGER NOT NULL,
	primary_score INTEGER NOT NULL,
	scaled_score INTEGER NOT NULL,
	grade_oge INTEGER,
	weak_topic_ids JSON NOT NULL,
	details JSON NOT NULL,
	started_at DATETIME NOT NULL,
	finished_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_mock_exams_exam_type ON mock_exams (exam_type);
CREATE INDEX ix_mock_exams_subject ON mock_exams (subject);
CREATE INDEX ix_mock_exams_user_id ON mock_exams (user_id);

CREATE TABLE notifications (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	kind VARCHAR(32) NOT NULL,
	title VARCHAR(160) NOT NULL,
	body TEXT NOT NULL,
	action_tab VARCHAR(32),
	action_topic_id VARCHAR(40),
	dedup_key VARCHAR(96),
	child_id INTEGER,
	is_read BOOLEAN NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(child_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_notifications_dedup_key ON notifications (dedup_key);
CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE TABLE parent_consent_requests (
	id INTEGER NOT NULL,
	token VARCHAR(96) NOT NULL,
	student_id INTEGER NOT NULL,
	parent_email VARCHAR(255) NOT NULL,
	parent_name VARCHAR(120),
	status VARCHAR(24) NOT NULL,
	consent_version VARCHAR(40) NOT NULL,
	declared_by_student BOOLEAN NOT NULL,
	email_confirmed BOOLEAN NOT NULL,
	authority_confirmed BOOLEAN NOT NULL,
	authority_basis VARCHAR(64),
	delivery_mode VARCHAR(24) NOT NULL,
	delivery_status VARCHAR(24) NOT NULL,
	email_code_hash VARCHAR(64),
	email_verified_at DATETIME,
	parent_action_at DATETIME,
	authority_checked_at DATETIME,
	authority_verification_method VARCHAR(48),
	is_demo_verification BOOLEAN NOT NULL,
	expires_at DATETIME NOT NULL,
	verified_at DATETIME,
	rejected_at DATETIME,
	revoked_at DATETIME,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(student_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_parent_consent_requests_student_id ON parent_consent_requests (student_id);
CREATE UNIQUE INDEX ix_parent_consent_requests_token ON parent_consent_requests (token);

CREATE TABLE parent_links (
	id INTEGER NOT NULL,
	parent_id INTEGER NOT NULL,
	child_id INTEGER NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_parent_child UNIQUE (parent_id, child_id),
	FOREIGN KEY(parent_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(child_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_parent_links_child_id ON parent_links (child_id);
CREATE INDEX ix_parent_links_parent_id ON parent_links (parent_id);

CREATE TABLE spaced_reviews (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	topic_id VARCHAR(40) NOT NULL,
	stage INTEGER NOT NULL,
	interval_days INTEGER NOT NULL,
	next_review_at DATETIME NOT NULL,
	last_score_pct INTEGER NOT NULL,
	updated_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_spaced_review_user_topic UNIQUE (user_id, topic_id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_spaced_reviews_topic_id ON spaced_reviews (topic_id);
CREATE INDEX ix_spaced_reviews_user_id ON spaced_reviews (user_id);

CREATE TABLE subscriptions (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	tariff_code VARCHAR(32) NOT NULL,
	subjects JSON NOT NULL,
	status VARCHAR(20) NOT NULL,
	starts_at DATETIME NOT NULL,
	expires_at DATETIME NOT NULL,
	auto_renew BOOLEAN NOT NULL,
	messages_limit INTEGER NOT NULL,
	messages_used INTEGER NOT NULL,
	part2_limit INTEGER NOT NULL,
	part2_used INTEGER NOT NULL,
	voice_minutes_limit INTEGER NOT NULL,
	voice_minutes_used INTEGER NOT NULL,
	tariff_version VARCHAR(32) NOT NULL,
	terms_version VARCHAR(40) NOT NULL,
	terms_snapshot JSON,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_subscriptions_user_id ON subscriptions (user_id);

CREATE TABLE tasks (
	id INTEGER NOT NULL,
	topic_id VARCHAR(40) NOT NULL,
	subject VARCHAR(10) NOT NULL,
	exam_type VARCHAR(10) NOT NULL,
	kim_number VARCHAR(20) NOT NULL,
	difficulty INTEGER NOT NULL,
	statement_md TEXT NOT NULL,
	answer VARCHAR(255) NOT NULL,
	solution_md TEXT NOT NULL,
	hints JSON NOT NULL,
	source VARCHAR(40) NOT NULL,
	legacy_source VARCHAR(40),
	license VARCHAR(40) NOT NULL,
	origin VARCHAR(32) NOT NULL,
	rights_status VARCHAR(24) NOT NULL,
	review_status VARCHAR(24) NOT NULL,
	subject_review_status VARCHAR(24) NOT NULL,
	editorial_review_status VARCHAR(24) NOT NULL,
	audio_review_status VARCHAR(24) NOT NULL,
	commercial_publish_allowed BOOLEAN NOT NULL,
	external_ai_allowed BOOLEAN NOT NULL,
	rights_basis_id INTEGER,
	publish_status VARCHAR(24) NOT NULL,
	allowed_channels JSON NOT NULL,
	answer_type VARCHAR(32),
	answer_spec JSON,
	family_id VARCHAR(80),
	template_version VARCHAR(32),
	seed_value INTEGER,
	parameters JSON,
	raw_hash VARCHAR(64),
	norm_hash VARCHAR(64),
	territory VARCHAR(32) NOT NULL,
	term_type VARCHAR(24) NOT NULL,
	valid_until DATETIME,
	attribution_text TEXT,
	responsible_id INTEGER,
	content_version_id INTEGER,
	is_active BOOLEAN NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_tasks_content_version_id ON tasks (content_version_id);
CREATE INDEX ix_tasks_difficulty ON tasks (difficulty);
CREATE INDEX ix_tasks_exam_type ON tasks (exam_type);
CREATE INDEX ix_tasks_family_id ON tasks (family_id);
CREATE INDEX ix_tasks_norm_hash ON tasks (norm_hash);
CREATE INDEX ix_tasks_raw_hash ON tasks (raw_hash);
CREATE INDEX ix_tasks_rights_basis_id ON tasks (rights_basis_id);
CREATE INDEX ix_tasks_subject ON tasks (subject);
CREATE INDEX ix_tasks_topic_id ON tasks (topic_id);

CREATE TABLE test_submissions (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	topic_id VARCHAR(40) NOT NULL,
	correct_count INTEGER NOT NULL,
	total INTEGER NOT NULL,
	score_pct INTEGER NOT NULL,
	passed BOOLEAN NOT NULL,
	details JSON NOT NULL,
	assessment_id INTEGER,
	graded BOOLEAN NOT NULL,
	scoring_revision VARCHAR(24) NOT NULL,
	needs_regrade BOOLEAN NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(topic_id) REFERENCES topics (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_test_submissions_assessment_id ON test_submissions (assessment_id);
CREATE INDEX ix_test_submissions_topic_id ON test_submissions (topic_id);
CREATE INDEX ix_test_submissions_user_id ON test_submissions (user_id);

CREATE TABLE tutor_messages (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	subject VARCHAR(10) NOT NULL,
	role VARCHAR(16) NOT NULL,
	mascot VARCHAR(20) NOT NULL,
	content TEXT NOT NULL,
	topic_id VARCHAR(40),
	task_id INTEGER,
	lecture_segment_id VARCHAR(64),
	cache_hit BOOLEAN NOT NULL,
	blocked_cheatsheet BOOLEAN NOT NULL,
	lite_mode BOOLEAN NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_tutor_messages_subject ON tutor_messages (subject);
CREATE INDEX ix_tutor_messages_user_id ON tutor_messages (user_id);

CREATE TABLE user_achievements (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	achievement_id INTEGER NOT NULL,
	unlocked_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT uq_user_achievement UNIQUE (user_id, achievement_id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(achievement_id) REFERENCES achievements (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_user_achievements_user_id ON user_achievements (user_id);

CREATE TABLE attempts (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	task_id INTEGER NOT NULL,
	topic_id VARCHAR(40) NOT NULL,
	user_answer VARCHAR(255) NOT NULL,
	correct BOOLEAN NOT NULL,
	used_hints INTEGER NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_attempts_task_id ON attempts (task_id);
CREATE INDEX ix_attempts_topic_id ON attempts (topic_id);
CREATE INDEX ix_attempts_user_id ON attempts (user_id);

CREATE TABLE content_dependencies (
	id INTEGER NOT NULL,
	version_id INTEGER NOT NULL,
	component_version_id INTEGER NOT NULL,
	relation VARCHAR(32) NOT NULL,
	required BOOLEAN NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(version_id) REFERENCES content_versions (id) ON DELETE CASCADE,
	FOREIGN KEY(component_version_id) REFERENCES content_versions (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_content_dependencies_component_version_id ON content_dependencies (component_version_id);
CREATE INDEX ix_content_dependencies_version_id ON content_dependencies (version_id);

CREATE TABLE content_permissions (
	id INTEGER NOT NULL,
	basis_id INTEGER NOT NULL,
	version_id INTEGER NOT NULL,
	channel VARCHAR(32) NOT NULL,
	commercial BOOLEAN NOT NULL,
	allowed BOOLEAN NOT NULL,
	restrictions JSON,
	PRIMARY KEY (id),
	FOREIGN KEY(basis_id) REFERENCES rights_bases (id) ON DELETE CASCADE,
	FOREIGN KEY(version_id) REFERENCES content_versions (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_content_permissions_basis_id ON content_permissions (basis_id);
CREATE INDEX ix_content_permissions_channel ON content_permissions (channel);
CREATE INDEX ix_content_permissions_version_id ON content_permissions (version_id);

CREATE TABLE content_releases (
	id INTEGER NOT NULL,
	version_id INTEGER NOT NULL,
	channel VARCHAR(32) NOT NULL,
	status VARCHAR(24) NOT NULL,
	activated_at DATETIME,
	revoked_at DATETIME,
	reason TEXT,
	PRIMARY KEY (id),
	FOREIGN KEY(version_id) REFERENCES content_versions (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_content_releases_channel ON content_releases (channel);
CREATE INDEX ix_content_releases_version_id ON content_releases (version_id);

CREATE TABLE content_reviews (
	id INTEGER NOT NULL,
	version_id INTEGER NOT NULL,
	subject_status VARCHAR(24) NOT NULL,
	legal_status VARCHAR(24) NOT NULL,
	editorial_status VARCHAR(24) NOT NULL,
	audio_status VARCHAR(24) NOT NULL,
	reviewer_id INTEGER,
	timestamp DATETIME NOT NULL,
	comment TEXT,
	PRIMARY KEY (id),
	FOREIGN KEY(version_id) REFERENCES content_versions (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_content_reviews_version_id ON content_reviews (version_id);

CREATE TABLE orders (
	id INTEGER NOT NULL,
	order_number VARCHAR(40) NOT NULL,
	buyer_id INTEGER NOT NULL,
	beneficiary_id INTEGER NOT NULL,
	tariff_code VARCHAR(32) NOT NULL,
	tariff_title VARCHAR(120) NOT NULL,
	base_price_rub INTEGER NOT NULL,
	discount_rub INTEGER NOT NULL,
	bonus_used INTEGER NOT NULL,
	final_price_rub INTEGER NOT NULL,
	promo_code VARCHAR(40),
	payment_method VARCHAR(20) NOT NULL,
	status VARCHAR(20) NOT NULL,
	payment_env VARCHAR(16) NOT NULL,
	auto_renew BOOLEAN NOT NULL,
	subscription_id INTEGER,
	idempotency_key VARCHAR(80),
	payment_method_revoked BOOLEAN NOT NULL,
	refund_status VARCHAR(24),
	refund_amount_rub INTEGER,
	npd_receipt_status VARCHAR(32),
	payment_webhook_id VARCHAR(80),
	tariff_version VARCHAR(32) NOT NULL,
	terms_version VARCHAR(40) NOT NULL,
	terms_snapshot JSON,
	receipt_demo JSON,
	created_at DATETIME NOT NULL,
	paid_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(buyer_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(beneficiary_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(subscription_id) REFERENCES subscriptions (id) ON DELETE SET NULL
)

;
CREATE INDEX ix_orders_beneficiary_id ON orders (beneficiary_id);
CREATE INDEX ix_orders_buyer_id ON orders (buyer_id);
CREATE INDEX ix_orders_idempotency_key ON orders (idempotency_key);
CREATE UNIQUE INDEX ix_orders_order_number ON orders (order_number);
CREATE INDEX ix_orders_payment_webhook_id ON orders (payment_webhook_id);

CREATE TABLE npd_receipts (
	id INTEGER NOT NULL,
	order_id INTEGER NOT NULL,
	event_key VARCHAR(100) NOT NULL,
	receipt_number VARCHAR(64),
	status VARCHAR(32) NOT NULL,
	service_name VARCHAR(255) NOT NULL,
	amount_rub INTEGER NOT NULL,
	refund_amount_rub INTEGER NOT NULL,
	tax_mode VARCHAR(32) NOT NULL,
	partner_ref VARCHAR(120),
	error_message TEXT,
	is_demo BOOLEAN NOT NULL,
	payment_env VARCHAR(16) NOT NULL,
	issued_at DATETIME,
	cancelled_at DATETIME,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(order_id) REFERENCES orders (id) ON DELETE CASCADE
)

;
CREATE UNIQUE INDEX ix_npd_receipts_event_key ON npd_receipts (event_key);
CREATE UNIQUE INDEX ix_npd_receipts_order_id ON npd_receipts (order_id);

CREATE TABLE order_refunds (
	id INTEGER NOT NULL,
	order_id INTEGER NOT NULL,
	event_key VARCHAR(100),
	amount_rub INTEGER NOT NULL,
	status VARCHAR(24) NOT NULL,
	reason TEXT,
	payment_env VARCHAR(16) NOT NULL,
	actor_id INTEGER,
	created_at DATETIME NOT NULL,
	completed_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(order_id) REFERENCES orders (id) ON DELETE CASCADE
)

;
CREATE UNIQUE INDEX ix_order_refunds_event_key ON order_refunds (event_key);
CREATE INDEX ix_order_refunds_order_id ON order_refunds (order_id);
