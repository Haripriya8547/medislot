from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.contrib import messages
from django.db.models import Q

from .models import ChatRoom, Message
from appointments.models import Appointment


class ChatListView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request):

        if request.user.role == 'PATIENT':

            appointments = Appointment.objects.filter(
                patient=request.user
            ).select_related(
                'doctor',
                'doctor__user'
            )

        elif request.user.role == 'DOCTOR':

            appointments = Appointment.objects.filter(
                doctor__user=request.user
            ).select_related(
                'patient',
                'doctor',
                'doctor__user'
            )

        else:
            return redirect('login')

        # Calculate unread messages for each conversation
        for appointment in appointments:

            chat_room = ChatRoom.objects.filter(
                appointment=appointment
            ).first()

            if chat_room:
                appointment.unread_count = chat_room.messages.filter(
                    is_read=False
                ).exclude(
                    sender=request.user
                ).count()
            else:
                appointment.unread_count = 0

        context = {
            'appointments': appointments,
        }

        return render(
            request,
            'chat/chat_list.html',
            context
        )


class ChatRoomView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request, appointment_id):

        appointment = get_object_or_404(
            Appointment.objects.select_related(
                'patient',
                'doctor',
                'doctor__user'
            ),
            id=appointment_id
        )

       
        if not (
            request.user == appointment.patient
            or request.user == appointment.doctor.user
        ):
            return redirect('login')

        chat_room, created = ChatRoom.objects.get_or_create(
            appointment=appointment
        )

        chat_messages = chat_room.messages.select_related(
            'sender'
        ).all()

     
        chat_messages.filter(
            is_read=False
        ).exclude(
            sender=request.user
        ).update(is_read=True)

        context = {
            'appointment': appointment,
            'chat_room': chat_room,
            'chat_messages': chat_messages,
        }

        return render(
            request,
            'chat/chat_room.html',
            context
        )

    def post(self, request, appointment_id):

        appointment = get_object_or_404(
            Appointment,
            id=appointment_id
        )

        if not (
            request.user == appointment.patient
            or request.user == appointment.doctor.user
        ):
            return redirect('login')

        if appointment.status not in ['PENDING', 'CONFIRMED']:
            messages.error(
                request,
                "Messaging is available only for active appointments."
            )
            return redirect(
                'chat-room',
                appointment_id=appointment.id
            )

        message_text = request.POST.get('message', '').strip()

        if message_text:

            chat_room, created = ChatRoom.objects.get_or_create(
                appointment=appointment
            )

            Message.objects.create(
                chat_room=chat_room,
                sender=request.user,
                message=message_text
            )

        return redirect(
            'chat-room',
            appointment_id=appointment.id
        )