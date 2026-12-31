import streamlit as st

def main():
    st.set_page_config(page_title="Get Set Learn", page_icon=":mortar_board:")

    if 'type' not in st.session_state:
        st.session_state['type'] = None

    # Each screen is imported only when shown, so the home page starts fast.
    match st.session_state['type']:
        case 'knowmore':
            from src.screens.know_more_screen import know_more
            know_more()
        case 'pay':
            from src.screens.pay_screen import pay_screen
            pay_screen()
        case 'Explore':
            from src.screens.hackathon_screen import hackathon_screen
            hackathon_screen()
        case None:
            from src.screens.home_screen import home_screen
            home_screen()

main()
