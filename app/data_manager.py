import mysql.connector
from mysql.connector import Error, IntegrityError
from app.db import get_connection
from app.db import get_connection as _real_connection
from datetime import datetime

class DataManager:
    @staticmethod
    def get_connection():
        return _real_connection()

    @staticmethod
    def verify_security_answer(email, answer):
        query = "SELECT security_answer FROM users WHERE email = %s"
        result = DataManager._execute_query(query, (email,), fetch_one=True)
        if result and result.get('security_answer') is not None:
            return result['security_answer'].strip().lower() == answer.strip().lower()
        return False

    @staticmethod
    def _execute_query(query, params=None, fetch_one=False, commit=False):
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params or ())

            if commit:
                conn.commit()

            if fetch_one:
                return cursor.fetchone()
            return cursor.fetchall()
        except Error as e:
            print(f"Database error: {e}")
            return None
        finally:
            try:
                if cursor:
                    cursor.close()
                if conn and conn.is_connected():
                    conn.close()
            except Exception:
                pass

    @staticmethod
    def _execute_update(query, params=None):
        conn = None
        cursor = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params or ())
            conn.commit()
            return {
                "success": True,
                "affected_rows": cursor.rowcount,
                "lastrowid": cursor.lastrowid
            }

        except IntegrityError as e:
            return {"success": False, "error": str(e)}
        except Error as e:
            return {"success": False, "error": str(e)}
        finally:
            try:
                if cursor:
                    cursor.close()
                if conn and conn.is_connected():
                    conn.close()
            except Exception:
                pass

    # Sites / events / images / reviews helpers
    @staticmethod
    def fetch_all_sites():
        query = "SELECT * FROM sites ORDER BY name"
        return DataManager._execute_query(query)

    @staticmethod
    def fetch_site_by_id(site_id):
        query = "SELECT * FROM sites WHERE site_id = %s"
        return DataManager._execute_query(query, (site_id,), fetch_one=True)

    @staticmethod
    def fetch_events_by_site(site_id):
        # Accept multiple schemas: some versions used start_date/end_date, others event_date
        query = """
        SELECT *
        FROM events
        WHERE site_id = %s AND (COALESCE(start_date, event_date) >= CURDATE() OR COALESCE(end_date, event_date) >= CURDATE())
        ORDER BY COALESCE(start_date, event_date)
        """
        return DataManager._execute_query(query, (site_id,))

    @staticmethod
    def fetch_images_by_site(site_id):
        # images table could have is_primary - order by it if present
        query = "SELECT * FROM images WHERE site_id = %s ORDER BY COALESCE(is_primary,0) DESC, image_id"
        return DataManager._execute_query(query, (site_id,))

    @staticmethod
    def fetch_reviews_by_site(site_id, limit=None):
        query = """
        SELECT r.*, u.username
        FROM reviews r
        JOIN users u ON r.user_id = u.user_id
        WHERE r.site_id = %s
        ORDER BY COALESCE(r.submitted_at, r.created_at, r.updated_at) DESC
        """
        if limit is not None:
            try:
                limit_int = int(limit)
                query += f" LIMIT {limit_int}"
            except Exception:
                pass
        return DataManager._execute_query(query, (site_id,))

    @staticmethod
    def fetch_sites_by_religion(religion):
        if not religion:
            query = "SELECT * FROM sites ORDER BY name"
            return DataManager._execute_query(query)

        religion = religion.strip()
        query = "SELECT * FROM sites WHERE BINARY religion = %s ORDER BY name"
        result = DataManager._execute_query(query, (religion,))
        return result

    # Users / auth helpers
    @staticmethod
    def get_user_by_id(user_id):
        query = "SELECT * FROM users WHERE user_id = %s"
        return DataManager._execute_query(query, (user_id,), fetch_one=True)

    @staticmethod
    def fetch_user(username):
        query = "SELECT * FROM users WHERE username = %s"
        return DataManager._execute_query(query, (username,), fetch_one=True)

    @staticmethod
    def get_user_by_email(email):
        query = "SELECT user_id, username, email, security_question, security_answer FROM users WHERE email = %s"
        return DataManager._execute_query(query, (email,), fetch_one=True)

    @staticmethod
    def validate_user_credentials(username, password_hash):
        query = """
        SELECT user_id, username, role, religion, explore_mode
        FROM users
        WHERE username = %s AND password_hash = %s
        """
        return DataManager._execute_query(query, (username, password_hash), fetch_one=True)

    @staticmethod
    def update_user_address(user_id, new_address):
        query = "UPDATE users SET address = %s WHERE user_id = %s"
        result = DataManager._execute_update(query, (new_address, user_id))

        if not result.get('success'):
            return result

        return {"success": True}

    @staticmethod
    def register_user(username, email, password_hash, security_question, security_answer):
        query = """
        INSERT INTO users (username, email, password_hash, role, security_question, security_answer)
        VALUES (%s, %s, %s, 'user', %s, %s)
        """
        try:
            result = DataManager._execute_update(
                query,
                (username, email, password_hash, security_question, security_answer)
            )

            if result.get('success'):
                return {"success": True, "user_id": result.get('lastrowid')}
            return result
        except IntegrityError:
            return {"success": False, "error": "Username or Email already in use"}

    @staticmethod
    def update_password(email, new_password_hash):
        query = "UPDATE users SET password_hash = %s WHERE email = %s"
        result = DataManager._execute_update(query, (new_password_hash, email))
        if result.get('success') and result.get('affected_rows') == 0:
            return {"success": False, "error": "Email not found"}
        return result

    @staticmethod
    def update_user_details(user_id, address=None, dob_str=None, religion=None):
        updates = []
        params = []

        if address is not None:
            updates.append("address = %s")
            params.append(address)
        if dob_str is not None:
            updates.append("dob = %s")
            params.append(dob_str)
        if religion is not None:
            updates.append("religion = %s")
            params.append(religion)

        if not updates:
            return {"success": False, "error": "No fields to update"}

        params.append(user_id)
        query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = %s"

        result = DataManager._execute_update(query, params)
        if result.get('success') and result.get('affected_rows') == 0:
            return {"success": False, "error": "User not found"}
        return result

    @staticmethod
    def update_user_religion(user_id, new_religion):
        query = "UPDATE users SET religion = %s WHERE user_id = %s"
        result = DataManager._execute_update(query, (new_religion, user_id))
        if result.get('success') and result.get('affected_rows') == 0:
            return {"success": False, "error": "User not found"}
        return result

    @staticmethod
    def update_username(user_id, new_username):
        sql = "UPDATE users SET username = %s WHERE user_id = %s"
        result = DataManager._execute_update(sql, (new_username, user_id))
        if result.get("success") and result.get("affected_rows", 0) == 0:
            return {"success": False, "error": "User not found"}
        return result

    @staticmethod
    def toggle_explore_mode(user_id, explore_mode):
        query = "UPDATE users SET explore_mode = %s WHERE user_id = %s"
        result = DataManager._execute_update(query, (explore_mode, user_id))
        if result.get('success') and result.get('affected_rows') == 0:
            return {"success": False, "error": "User not found"}
        return result

    # Feedback and ratings
    @staticmethod
    def submit_rating(user_id, rating):
        query = """
        INSERT INTO ratings (user_id, rating, submitted_at)
        VALUES (%s, %s, NOW())
        """
        return DataManager._execute_update(query, (user_id, rating))

    @staticmethod
    def submit_feedback(user_id, feedback_text):
        query = """
        INSERT INTO feedback (user_id, feedback_text, submitted_at)
        VALUES (%s, %s, NOW())
        """
        return DataManager._execute_update(query, (user_id, feedback_text))

    # Favorites
    @staticmethod
    def add_favorite(user_id, site_name):
        query = "INSERT IGNORE INTO favorites (user_id, site_name) VALUES (%s, %s)"
        return DataManager._execute_update(query, (user_id, site_name))

    @staticmethod
    def remove_favorite(user_id, site_name):
        query = "DELETE FROM favorites WHERE user_id = %s AND site_name = %s"
        return DataManager._execute_update(query, (user_id, site_name))

    @staticmethod
    def fetch_favorites(user_id):
        query = "SELECT site_name FROM favorites WHERE user_id = %s"
        result = DataManager._execute_query(query, (user_id,))
        return [row['site_name'] for row in result] if result else []

    # Combined activity reader (no new table; reads signup, feedback, ratings, reviews)
    @staticmethod
    def _parse_timestamp_for_sort(ts):
        # helper: accept datetime or string like 'YYYY-MM-DD HH:MM:SS'
        if ts is None:
            return datetime.min
        if isinstance(ts, datetime):
            return ts
        try:
            # covers ISO format or 'YYYY-MM-DD HH:MM:SS'
            return datetime.fromisoformat(str(ts))
        except Exception:
            try:
                return datetime.strptime(str(ts), '%Y-%m-%d %H:%M:%S')
            except Exception:
                return datetime.min

    @staticmethod
    def fetch_combined_user_activity(user_id, limit=None):
        """
        Build a combined activity list from existing tables.
        Returns list of dicts: { 'timestamp': <ISO-string>, 'action': <str>, 'metadata': dict } sorted newest-first.
        Actions included: 'signup' (users.created_at), 'feedback' (feedback.submitted_at),
        'rating' (ratings.submitted_at), 'review' (reviews.submitted_at).
        """
        if user_id is None:
            return []

        entries = []

        # 1) signup time (users.created_at)
        try:
            row = DataManager._execute_query("SELECT created_at FROM users WHERE user_id = %s", (user_id,), fetch_one=True)
            if row:
                created_at = row.get('created_at')
                entries.append({
                    "timestamp": created_at,
                    "action": "signup",
                    "metadata": {}
                })
        except Exception as e:
            print("fetch_combined_user_activity: users query error:", e)

        # 2) feedbacks
        try:
            rows = DataManager._execute_query(
                "SELECT feedback_id, feedback_text, submitted_at FROM feedback WHERE user_id = %s",
                (user_id,)
            ) or []
            for r in rows:
                entries.append({
                    "timestamp": r.get('submitted_at'),
                    "action": "feedback",
                    "metadata": {
                        "feedback_id": r.get('feedback_id'),
                        "text": r.get('feedback_text')
                    }
                })
        except Exception as e:
            print("fetch_combined_user_activity: feedback query error:", e)

        # 3) ratings
        try:
            rows = DataManager._execute_query(
                "SELECT rating_id, rating, submitted_at FROM ratings WHERE user_id = %s",
                (user_id,)
            ) or []
            for r in rows:
                entries.append({
                    "timestamp": r.get('submitted_at'),
                    "action": "rating",
                    "metadata": {
                        "rating_id": r.get('rating_id'),
                        "rating": r.get('rating')
                    }
                })
        except Exception as e:
            print("fetch_combined_user_activity: ratings query error:", e)

        # 4) reviews
        try:
            rows = DataManager._execute_query(
                "SELECT review_id, site_id, review_text, submitted_at FROM reviews WHERE user_id = %s",
                (user_id,)
            ) or []
            for r in rows:
                entries.append({
                    "timestamp": r.get('submitted_at'),
                    "action": "review",
                    "metadata": {
                        "review_id": r.get('review_id'),
                        "site_id": r.get('site_id'),
                        "text": r.get('review_text')
                    }
                })
        except Exception as e:
            print("fetch_combined_user_activity: reviews query error:", e)

        # prepare parsed timestamps for sorting
        for e in entries:
            e['_parsed_ts'] = DataManager._parse_timestamp_for_sort(e.get("timestamp"))

        entries.sort(key=lambda x: x['_parsed_ts'], reverse=True)

        if limit is not None:
            try:
                limit_int = int(limit)
                entries = entries[:limit_int]
            except Exception:
                pass

        # normalize timestamp strings and cleanup
        for e in entries:
            ts = e.get('timestamp')
            if isinstance(ts, datetime):
                e['timestamp'] = ts.isoformat(sep=' ')
            else:
                e['timestamp'] = str(ts) if ts is not None else ''
            e.pop('_parsed_ts', None)

        return entries

# Module-level exports
fetch_all_sites = DataManager.fetch_all_sites
fetch_site_by_id = DataManager.fetch_site_by_id
fetch_events_by_site = DataManager.fetch_events_by_site
fetch_images_by_site = DataManager.fetch_images_by_site
fetch_reviews_by_site = DataManager.fetch_reviews_by_site
fetch_user = DataManager.fetch_user
validate_user_credentials = DataManager.validate_user_credentials
register_user = DataManager.register_user
get_user_by_email = DataManager.get_user_by_email
update_password = DataManager.update_password
update_user_details = DataManager.update_user_details
get_user_by_id = DataManager.get_user_by_id
fetch_sites_by_religion = DataManager.fetch_sites_by_religion
update_user_religion = DataManager.update_user_religion
submit_rating = DataManager.submit_rating
submit_feedback = DataManager.submit_feedback
toggle_explore_mode = DataManager.toggle_explore_mode
update_user_address = DataManager.update_user_address
update_username = DataManager.update_username
add_favorite = DataManager.add_favorite
remove_favorite = DataManager.remove_favorite
fetch_favorites = DataManager.fetch_favorites
fetch_combined_user_activity = DataManager.fetch_combined_user_activity
