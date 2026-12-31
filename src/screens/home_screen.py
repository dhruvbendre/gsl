import streamlit as st
from src.ui.home_layout import home_header
from src.components.register_dialog import register_dialog

def home_screen():
    home_header()
    st.video("https://youtu.be/QTPSSerVZsc?si=tOKK4BglVKpj57EG")
    col1,col2,col3 = st.columns(3)
    with col1:
        if st.button("Register !",key="btn1",width="stretch"):
            register_dialog()

    with col2:
        with open("assets/STEM_Hackathon_Brochure.pdf", "rb") as file:
            st.download_button(
                label="Brochure",
                data=file,
                file_name="STEM_Hackathon_Brochure.pdf", 
                mime="application/pdf",                 
                key="h1_broch",
                width="stretch"
            )
    with col3:
        if st.button("Know More",width="stretch"):
            st.session_state.type = "knowmore"
            st.rerun()
            




    st.header("All About The Event",text_alignment="center")
    st.write("The Get Set Learn STEM Hackathon is a platform for school students to turn ideas into innovative solutions. Participants will tackle real-world challenges, collaborate with peers, and apply STEM concepts to create impactful projects.")
    st.markdown("""
        <div class="card-container">
            <div class="info-card">
                <div class="card-title">What is STEM?</div>
                <div class="card-body">
                    A STEM Hackathon is an exciting challenge where teams build real-world inventions using Science, Technology, Engineering, and Math!
                </div>
            </div>
            <div class="info-card">
                <div class="card-title">Learn & Grow</div>
                <div class="card-body">
                    Kids team up to tackle awesome puzzles, code cool programs, and showcase their creative ideas within a 24-72 hour timeline.
                </div>
            </div>
            <div class="info-card">
                <div class="card-title">Awesome Prizes</div>
                <div class="card-body">
                    Show off your innovation to judges, win cool medals, and take home fantastic tech gadgets for your hard work!
                </div>
            </div>
           <div class="info-card">
    <div class="card-title">Mentors</div>
    <div class="card-body">
        <strong>50+ Industry Experts</strong><br>
        Guidance from AI, Robotics, Coding, Design, and STEM professionals throughout the hackathon.
    </div>
    </div>

    <div class="info-card">
        <div class="card-title">Event Days</div>
        <div class="card-body">
            <strong>23–24 June 2026 (event ended)</strong><br>
            2 days of innovation, workshops, mentoring sessions, project building, and final presentations.
        </div>
    </div>

    <div class="info-card">
        <div class="card-title">Past Event</div>
        <div class="card-body">
            <strong>Registration closed 10 June 2026</strong><br>
            You can still try the registration steps as a demo. Please do not send a payment.
        </div>
    </div>
    </div>
    """, unsafe_allow_html=True)


    if st.button("Explore more"):
        st.session_state['type']='Explore'
        st.rerun()
