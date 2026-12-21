from fastapi import HTTPException
from datetime import datetime, timezone
from database.bd import get_connection

def DeleteCommentUser(admin,comment_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = %s",(admin,))
        admin_data = cursor.fetchone()
        if admin_data is None:
            raise HTTPException(status_code=401, detail="Администратор не найден")

        admin_role = admin_data[0]
        if admin_role not in ("super_admin", "admin"):
            raise HTTPException(status_code=401, detail="У вас нет прав")
        
        cursor.execute("SELECT id from comments where id = %s",(comment_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
                
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("DELETE FROM comments WHERE id = %s",(comment_id,))

        cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (admin,"delete","comment",comment_id,now))
        conn.commit()
        return {"message": "Комментарий удален"}

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def PostComment(movie_id,text,current_user):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM movies WHERE id = %s",(movie_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("INSERT INTO comments(user_id,movie_id,text,created_at) VALUES (%s,%s,%s,%s) RETURNING id",(current_user["id"],movie_id,text.text,datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")))
        comment_id = cursor.fetchone()[0]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if current_user["role"] in ("super_admin","admin"):
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (current_user["id"],"post","comment",comment_id,now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                    (current_user["id"],"post","comment",now))
        conn.commit()
        return{"id":comment_id,"movie_id":movie_id,"text":text.text}

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def CommentView(id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT c.id,c.text,c.created_at,u.username FROM comments c JOIN users u ON u.id = c.user_id WHERE movie_id = %s ORDER BY c.id DESC",(id,))
        comments = cursor.fetchall()
        return [{"id":i[0],"text":i[1],"created_at":i[2],"username":i[3]} for i in comments]
    except Exception:
        raise HTTPException(status_code=403)
    finally:
        conn.close()

def CommentsListAll():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT c.id,m.title,u.username,c.text,c.created_at FROM comments c JOIN users u ON u.id = c.user_id JOIN movies m ON m.id = c.movie_id ORDER BY c.id DESC")
        users = cursor.fetchall()
        return [{"id":i[0],"movie_title":i[1],"username":i[2],"text":i[3],"created_at":i[4]} for i in users]
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def delete_yourself_comment(id,user_id,movie_id,role):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM comments WHERE id = %s AND user_id = %s AND movie_id = %s",(id,user_id,movie_id))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=401)
        cursor.execute("DELETE FROM comments WHERE id = %s AND user_id = %s AND movie_id = %s",(id,user_id,movie_id))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if role in ("super_admin","admin"):
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (user_id,"delete","yourself comment",id,now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                    (user_id,"delete","yourself comment",now))
        conn.commit()
        return{"id":id,"message":"Коммент удален"}
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    finally:
        conn.close()

def add_reaction(user_id,comment_id,reaction,role):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM comments WHERE id = %s",(comment_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("INSERT INTO comments_reaction(user_id,comment_id,reaction) VALUES(%s,%s,%s) ON CONFLICT (user_id,comment_id) DO UPDATE SET reaction = EXCLUDED.reaction",(user_id,comment_id,reaction))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if role in ("super_admin","admin"):
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (user_id,"add","reaction",comment_id,now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                    (user_id,"add","reaction",now))
        conn.commit()
        return{"message":"Реакция поставлена"}
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=404)
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    finally:
        conn.close()

def delete_reaction(user_id,comment_id,role):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM comments WHERE id = %s",(comment_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("DELETE FROM comments_reaction WHERE user_id = %s AND comment_id = %s",(user_id,comment_id))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if role in ("super_admin","admin"):
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (user_id,"delete","reaction",comment_id,now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                    (user_id,"delete","reaction",now))
        conn.commit()
        return{"message":"Реакция удалена"}
    except HTTPException:
        conn.rollback()
        raise HTTPException(status_code=404)
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=404)
    finally:
        conn.close()

def show_reactions(comment_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FILTER (WHERE reaction = 1), COUNT(*) FILTER (WHERE reaction = -1) FROM comments_reaction WHERE comment_id = %s",(comment_id,))
        data = cursor.fetchone()
        return {"comment_id":comment_id,"likes":data[0],"dislikes":data[1]}
    except Exception:
        raise HTTPException(status_code=400)
    finally:
        conn.close()

def ReportComment(comment_id,current_user):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM comments WHERE id = %s",(comment_id,))
        ishave = cursor.fetchone()
        if ishave is None:
            raise HTTPException(status_code=404)
        cursor.execute("INSERT INTO report_comment(user_id,comment_id) VALUES (%s,%s) ON CONFLICT (user_id,comment_id) DO NOTHING RETURNING id",(current_user["id"],comment_id))
        report = cursor.fetchone()
        if report is None:
            raise HTTPException(status_code=409, detail="Вы уже кинули репорт на этот коммент")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        if current_user["role"] in ("super_admin","admin"):
            cursor.execute("INSERT INTO admin_logs(admin_id,action,target_type,target_id,created_at) VALUES(%s,%s,%s,%s,%s)",
                    (current_user["id"],"report","comment",comment_id,now))
        else:
            cursor.execute("INSERT INTO user_logs(user_id,action,target_type,created_at) VALUES(%s,%s,%s,%s)",
                    (current_user["id"],"report","comment",now))
        conn.commit()
        return{"id":report[0],"user_id":current_user["id"],"comment_id":comment_id}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def ShowReports():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT r.id,r.user_id,u.username,r.comment_id,c.text,c.user_id,author.username,c.movie_id FROM report_comment r JOIN comments c ON r.comment_id = c.id JOIN users u ON u.id = r.user_id JOIN users author ON author.id = c.user_id ORDER BY r.id DESC")
        reports = cursor.fetchall()
        return [{"id": i[0],"user_id": i[1],"username": i[2],"comment_id": i[3],"comment_text": i[4],"author_id": i[5],"author_username": i[6],"movie_id": i[7]}for i in reports]
    finally:
        conn.close()