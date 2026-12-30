# Android entry point: starts the same server inside the app
import os, pkgutil, threading

def start(qjs):
    os.environ["QJS"] = qjs
    import app
    from werkzeug.serving import make_server
    app.app.view_functions["home"] = lambda: app.app.response_class(
        pkgutil.get_data("static", "index.html"), mimetype="text/html")
    server = make_server("127.0.0.1", 0, app.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_port
